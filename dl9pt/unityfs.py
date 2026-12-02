"""Remonta um arquivo UnityFS (bundle / data.unity3d) em streaming, trocando só alguns nós.

Os arquivos do jogo têm gigabytes depois de descomprimidos; carregar tudo na memória para regravar
não é viável. Aqui o original é lido bloco a bloco, os nós trocados entram no lugar dos antigos e o
resultado é recomprimido em blocos LZ4 de 128 KB.
"""
import io
import os
import struct

import lz4.block

Z = bytes(1)
BLOCO = 131072


def _cstr(f):
    b = b""
    while True:
        c = f.read(1)
        if c == Z:
            return b
        b += c


def remontar(origem, destino, trocas):
    """trocas: {nome do nó: bytes novos}. Grava o resultado em destino (pode ser outro arquivo)."""
    f = open(origem, "rb")
    sig = _cstr(f); ver = struct.unpack(">I", f.read(4))[0]; uv = _cstr(f); ur = _cstr(f)
    _, csize, usize, flags = struct.unpack(">qIII", f.read(20))
    if ver >= 7:
        f.seek((f.tell() + 15) // 16 * 16)
    if flags & 0x80:
        raise RuntimeError("formato de arquivo não suportado (blocksinfo no fim)")
    comp = flags & 0x3F
    if comp not in (0, 2, 3):
        raise RuntimeError(f"compressão não suportada: {comp}")
    biraw = f.read(csize)
    bi = lz4.block.decompress(biraw, usize) if comp in (2, 3) else biraw
    p = 16
    nblocos = struct.unpack(">i", bi[p:p + 4])[0]; p += 4
    blocos = []
    for _ in range(nblocos):
        u, c, fl = struct.unpack(">IIH", bi[p:p + 10]); p += 10; blocos.append((u, c, fl))
    nnos = struct.unpack(">i", bi[p:p + 4])[0]; p += 4
    nos = []
    for _ in range(nnos):
        off, sz, fl = struct.unpack(">qqI", bi[p:p + 20]); p += 20
        e = bi.index(Z, p); nome = bi[p:e].decode(); p = e + 1
        nos.append([off, sz, fl, nome])
    for nome in trocas:
        if not any(n[3] == nome for n in nos):
            raise RuntimeError(f"parte '{nome}' não encontrada no arquivo")
    pos = 0
    for off, sz, _, _ in nos:
        if off != pos:
            raise RuntimeError("partes fora de ordem no arquivo")
        pos += sz
    inicio = (f.tell() + 15) // 16 * 16 if ver >= 7 else f.tell()

    def pedacos_originais():
        f.seek(inicio)
        for u, c, fl in blocos:
            raw = f.read(c)
            yield raw if (fl & 0x3F) == 0 else lz4.block.decompress(raw, u)

    class Leitor:
        def __init__(self):
            self.g = pedacos_originais(); self.buf = b""

        def pegar(self, n):
            while n > 0:
                if not self.buf:
                    self.buf = next(self.g)
                k = min(n, len(self.buf), 1 << 22)
                yield self.buf[:k]; self.buf = self.buf[k:]; n -= k

        def pular(self, n):
            for _ in self.pegar(n):
                pass

    def fluxo_novo():
        r = Leitor()
        for _, sz, _, nome in nos:
            if nome in trocas:
                r.pular(sz); yield trocas[nome]
            else:
                yield from r.pegar(sz)

    tmp = destino + ".tmp"
    out = open(tmp, "wb")
    novos = []
    buf = bytearray()

    def descarregar(b):
        c = lz4.block.compress(bytes(b), mode="default", store_size=False)
        if len(c) >= len(b):
            novos.append((len(b), len(b), 0)); out.write(bytes(b))
        else:
            novos.append((len(b), len(c), 2)); out.write(c)

    for pedaco in fluxo_novo():
        buf += pedaco
        while len(buf) >= BLOCO:
            descarregar(buf[:BLOCO]); del buf[:BLOCO]
    if buf:
        descarregar(buf)
    out.close()
    f.close()

    pos = 0
    for n in nos:
        if n[3] in trocas:
            n[1] = len(trocas[n[3]])
        n[0] = pos; pos += n[1]
    w = io.BytesIO()
    w.write(Z * 16); w.write(struct.pack(">i", len(novos)))
    for u, c, fl in novos:
        w.write(struct.pack(">IIH", u, c, fl))
    w.write(struct.pack(">i", len(nos)))
    for off, sz, fl, nome in nos:
        w.write(struct.pack(">qqI", off, sz, fl)); w.write(nome.encode() + Z)
    nbi = w.getvalue()
    cbi = lz4.block.compress(nbi, mode="default", store_size=False)
    nflags = (flags & ~0x3F & ~0x80) | 2
    hdr = io.BytesIO()
    hdr.write(sig + Z + struct.pack(">I", ver) + uv + Z + ur + Z)
    pos_tamanho = hdr.tell()
    hdr.write(struct.pack(">qIII", 0, len(cbi), len(nbi), nflags))
    h = hdr.getvalue()
    if ver >= 7:
        h += Z * ((16 - len(h) % 16) % 16)
    pad = Z * ((16 - (len(h) + len(cbi)) % 16) % 16) if ver >= 7 else b""
    total = len(h) + len(cbi) + len(pad) + os.path.getsize(tmp)
    hb = bytearray(h); hb[pos_tamanho:pos_tamanho + 8] = struct.pack(">q", total)
    with open(destino, "wb") as fo:
        fo.write(bytes(hb)); fo.write(cbi); fo.write(pad)
        with open(tmp, "rb") as ft:
            while True:
                b = ft.read(1 << 24)
                if not b:
                    break
                fo.write(b)
    os.remove(tmp)

"""As etapas da tradução do Duck Life 9.

Onde fica o texto do jogo:
- data.unity3d: interface (menus, mapa, Salão, configurações) e TextAssets (itens, habilidades, tutoriais...).
- localgamescenes_*.bundle e localgamecontent_*.bundle (Addressables): textos de cena, diálogos dos NPCs
  e a fonte "Nice Sugar", que só tem ASCII e ganha as letras acentuadas aqui.
- Managed/Assembly-CSharp.dll: textos que estão no código (feito por dll.ps1, com o Mono.Cecil).

A tradução vem indexada pelo hash (SHA-1, 16 primeiros dígitos) da frase em inglês: o texto original do
jogo não é distribuído. Diálogos e TextAssets vêm inteiros em português, localizados pelo id do objeto.
"""
import glob
import hashlib
import io
import os

from .core import DATA, carregar_dados, dados_dir
from .unityfs import remontar

CHAVES = {"m_text", "serializedText", "english", "raceName", "raceTaunt", "npcName", "shoutText", "description",
          "gordonName", "quoteWin", "quoteLose", "shopkeeperName", "minigameLocationDisplayName",
          "newSceneNamePretty", "enterButtonLabel", "characterName", "m_Text", "name",
          "taunt", "hatShopName", "costumeShopName", "shoeShopName"}
AA = DATA + "/StreamingAssets/aa/StandaloneWindows64"


def chave(texto):
    return hashlib.sha1(texto.encode("utf-8")).hexdigest()[:16]


def _alvo(caminho, k):
    if k in ("name", "description"):    # 'name' e 'description' só dentro das skins do Bando
        return "flockSkins[]" in caminho
    return k in CHAVES


class Campos:
    def __init__(self):
        self.mapa = carregar_dados("campos.json")
        self.n = 0

    def aplicar(self, x, caminho=""):
        mudou = False
        if isinstance(x, dict):
            for k, v in list(x.items()):
                if isinstance(v, str):
                    if _alvo(caminho, k) and v:
                        pt = self.mapa.get(chave(v))
                        if pt is not None and pt != v:
                            x[k] = pt; self.n += 1; mudou = True
                elif self.aplicar(v, caminho + "." + k):
                    mudou = True
        elif isinstance(x, list):
            for v in x:
                if not isinstance(v, str) and self.aplicar(v, caminho + "[]"):
                    mudou = True
        return mudou


def _textos(env, grupo, log):
    """Troca os TextAssets traduzidos (diálogos, itens...) mantendo o tipo de quebra de linha do original."""
    tabela = carregar_dados("textos.json")[grupo]
    alterados, n = set(), 0
    for o in env.objects:
        if o.type.name != "TextAsset":
            continue
        x = tabela.get(str(o.path_id))
        if not x:
            continue
        d = o.read()
        if d.m_Name != x["nome"]:
            continue
        orig = d.m_Script if isinstance(d.m_Script, str) else d.m_Script.decode("utf-8", "surrogateescape")
        novo = x["pt"].replace("\r\n", "\n")
        if "\r\n" in orig:
            novo = novo.replace("\n", "\r\n")
        if novo == orig:
            continue
        d.m_Script = novo
        d.save()
        alterados.add(o.assets_file)
        n += 1
    log(f"  {n} textos de diálogo e de dados")
    return alterados


def _campos(env, campos):
    alterados = set()
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            t = o.read_typetree()
        except Exception:
            continue
        if campos.aplicar(t):
            o.save_typetree(t)
            alterados.add(o.assets_file)
    return alterados


def _sf_bytes(env, alterados):
    """{nome do nó no arquivo: bytes} para cada SerializedFile alterado."""
    out = {}
    for nome, sf in env.file.files.items():
        if sf in alterados:
            out[nome] = sf.save()
    return out


def data_unity3d(bk, log=print):
    import UnityPy
    from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
    rel = DATA + "/data.unity3d"
    orig = bk.original(rel)
    env = UnityPy.load(orig)
    gen = TypeTreeGenerator(env.objects[0].assets_file.unity_version)
    gen.load_local_game(bk.game)
    env.typetree_generator = gen
    campos = Campos()
    alterados = _campos(env, campos)
    log(f"  {campos.n} textos da interface")
    alterados |= _textos(env, "data", log)
    trocas = _sf_bytes(env, alterados)
    del env
    remontar(orig, bk.atual(rel), trocas)
    bk.registrar(rel)


def _achar(game, prefixo):
    achados = glob.glob(os.path.join(game, *AA.split("/"), prefixo + "*.bundle"))
    if not achados:
        raise SystemExit(f"Não achei o arquivo {prefixo}*.bundle do jogo.")
    return AA + "/" + os.path.basename(achados[0])


def cenas(bk, log=print):
    import UnityPy
    rel = _achar(bk.game, "localgamescenes")
    orig = bk.original(rel)
    env = UnityPy.load(orig)
    campos = Campos()
    _campos(env, campos)
    dados = env.file.save(packer="original")
    with open(bk.atual(rel), "wb") as f:
        f.write(dados)
    bk.registrar(rel)
    log(f"  {campos.n} textos das cenas")


def consertar_fonte(ttf):
    """Acrescenta as letras acentuadas do português a uma fonte só com ASCII, compondo letra + acento
    com os próprios glifos da fonte (` ^ ~ ,). Devolve os bytes da fonte nova."""
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont
    font = TTFont(io.BytesIO(ttf))
    gs = font.getGlyphSet(); cmap = font.getBestCmap()

    def limites(nome):
        bp = BoundsPen(gs); gs[nome].draw(bp); return bp.bounds
    acentos = {"acute": ("`", True), "grave": ("`", False), "circ": ("^", False), "tilde": ("~", False)}
    lista = {"á": ("a", "acute"), "à": ("a", "grave"), "â": ("a", "circ"), "ã": ("a", "tilde"), "é": ("e", "acute"), "ê": ("e", "circ"),
             "í": ("i", "acute"), "ó": ("o", "acute"), "ô": ("o", "circ"), "õ": ("o", "tilde"), "ú": ("u", "acute"),
             "Á": ("A", "acute"), "À": ("A", "grave"), "Â": ("A", "circ"), "Ã": ("A", "tilde"), "É": ("E", "acute"), "Ê": ("E", "circ"),
             "Í": ("I", "acute"), "Ó": ("O", "acute"), "Ô": ("O", "circ"), "Õ": ("O", "tilde"), "Ú": ("U", "acute"),
             "ç": ("c", "cedilla"), "Ç": ("C", "cedilla")}
    ordem = font.getGlyphOrder()
    for ch, (base, ac) in lista.items():
        if ord(ch) in cmap:
            continue
        bn = cmap[ord(base)]; bb = limites(bn); adv = font["hmtx"][bn][0]
        pen = TTGlyphPen(gs); gs[bn].draw(pen); esc = 0.62
        if ac == "cedilla":
            cn = cmap[ord(",")]; cb = limites(cn)
            dx = adv / 2 - (cb[0] + cb[2]) / 2 * esc
            dy = bb[1] - cb[3] * esc + 40
            gs[cn].draw(TransformPen(pen, (esc, 0, 0, esc, dx, dy)))
        else:
            src, espelho = acentos[ac]; an = cmap[ord(src)]; ab = limites(an)
            sx = -esc if espelho else esc
            dx = adv / 2 - (ab[0] + ab[2]) / 2 * sx
            dy = bb[3] + 60 - ab[1] * esc
            gs[an].draw(TransformPen(pen, (sx, 0, 0, esc, dx, dy)))
        nome = "uni%04X" % ord(ch)
        font["glyf"].glyphs[nome] = pen.glyph(); ordem.append(nome)
        font["hmtx"].metrics[nome] = (adv, font["hmtx"][bn][1])
        for t in font["cmap"].tables:
            if t.isUnicode():
                t.cmap[ord(ch)] = nome
    font.setGlyphOrder(ordem); font["glyf"].glyphOrder = ordem
    for t in ("LTSH", "hdmx", "VDMX", "kern", "GPOS", "GSUB"):
        if t in font:
            del font[t]
    if "post" in font:
        font["post"].formatType = 3.0
    out = io.BytesIO(); font.save(out)
    return out.getvalue()


def conteudo(bk, log=print):
    import UnityPy
    rel = _achar(bk.game, "localgamecontent")
    orig = bk.original(rel)
    env = UnityPy.load(orig)
    campos = Campos()
    alterados = _campos(env, campos)
    log(f"  {campos.n} textos do conteúdo")
    for o in env.objects:
        if o.type.name == "Font":
            d = o.read()
            if d.m_Name == "Nice Sugar" and d.m_FontData:
                d.m_FontData = consertar_fonte(bytes(d.m_FontData)); d.save()
                alterados.add(o.assets_file)
                log("  acentos na fonte Nice Sugar")
    alterados |= _textos(env, "content", log)
    trocas = _sf_bytes(env, alterados)
    del env
    remontar(orig, bk.atual(rel), trocas)
    bk.registrar(rel)


def dll(bk, log=print):
    import subprocess
    import tempfile
    rel = DATA + "/Managed/Assembly-CSharp.dll"
    orig = bk.original(rel)
    d = dados_dir()
    with tempfile.TemporaryDirectory() as tmp:
        saida = os.path.join(tmp, "Assembly-CSharp.dll")
        cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(d, "dll.ps1"),
               "-Cecil", os.path.join(d, "Mono.Cecil.dll"), "-Origem", orig, "-Destino", saida,
               "-Managed", os.path.dirname(bk.atual(rel)), "-Mapa", os.path.join(d, "dll.json"), "-Nomes", os.path.join(d, "nomes.tsv")]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        for linha in (r.stdout or "").splitlines():
            if linha.strip():
                log("  " + linha.strip())
        if r.returncode != 0 or not os.path.isfile(saida):
            raise SystemExit("Falhou a etapa dos textos do código do jogo:\n" + (r.stderr or r.stdout or "")[-1500:])
        with open(saida, "rb") as f:
            novo = f.read()
    with open(bk.atual(rel), "wb") as f:
        f.write(novo)
    bk.registrar(rel)

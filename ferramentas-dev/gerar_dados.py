"""Gera a pasta dados/ do instalador a partir do projeto de tradução.

Uso: python ferramentas-dev/gerar_dados.py "<pasta do projeto Duck Life 9>"
- campos.json: hash do texto em inglês -> português (campos dos bundles e do data.unity3d; mapa_bundle.json)
- textos.json: {"content"|"data": {path_id: {"nome", "pt"}}} (dialogos_pt e dados_pt, pelos manifestos)
- dll.json:    {"Tipo::Metodo#n": {hash do inglês: português}} (mapa_dll.json)
- nomes.tsv:   nomes exibidos no texto flutuante (mapa_nomes.tsv), usados pelo dicionário que vai na DLL
"""
import json, os, shutil, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from dl9pt.patch import chave

proj = sys.argv[1]
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dados")
L = lambda n: json.load(open(os.path.join(proj, n), encoding="utf-8"))

campos = {chave(en): pt for en, pt in L("mapa_bundle.json").items() if en and pt != en}
json.dump(campos, open(os.path.join(D, "campos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)

textos = {"content": {}, "data": {}}
for man, pasta, grupo_de in (("dialogos_manifesto.json", "dialogos_pt", lambda x: "content" if x["bundle"] == "localgamecontent" else None),
                             ("dados_manifesto.json", "dados_pt", lambda x: "data")):
    for x in L(man):
        g = grupo_de(x)
        arq = os.path.join(proj, pasta, x["arq"])
        if g and os.path.exists(arq):
            # lê sem converter as quebras de linha e limpa o \r que sobrou em alguns arquivos (\r\r\n vira \r\n)
            texto = open(arq, encoding="utf-8", newline="").read().replace("\r\r\n", "\r\n")
            textos[g][str(x["path_id"])] = {"nome": x["nome"], "pt": texto}
json.dump(textos, open(os.path.join(D, "textos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

dll = {}
for k, pares in L("mapa_dll.json").items():
    d = {chave(en): pt for en, pt in pares if pt != en}
    if d:
        dll[k] = d
json.dump(dll, open(os.path.join(D, "dll.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

shutil.copy(os.path.join(proj, "mapa_nomes.tsv"), os.path.join(D, "nomes.tsv"))
print("campos", len(campos), "| textos", {k: len(v) for k, v in textos.items()}, "| dll", len(dll))

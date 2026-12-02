# Duck Life 9: The Flock — Tradução PT-BR

Tradução para português do Brasil do jogo **Duck Life 9: The Flock** (Wix Games, Steam).

> Tradução de fãs, sem fins lucrativos e sem vínculo com a Wix Games, **feita por IA (Claude Code, da Anthropic) com revisão do criador**. Você precisa ter o jogo original na Steam; o instalador **não contém nem distribui nenhum arquivo do jogo**, ele altera a sua cópia local.

## O que está traduzido

- Diálogos de todos os patos e personagens, com os botões de resposta.
- Menus, mapa, Salão, configurações, tela inicial e notificações.
- Itens, habilidades, comidas, tutoriais, pensamentos dos patos e comentários das corridas.
- Textos que ficam no código do jogo: alertas do Bando, botões e dicas de treino.
- **Acentos funcionando:** a fonte Nice Sugar só tinha letras sem acento; o instalador monta `á à â ã é ê í ó ô õ ú ç` com os traços da própria fonte.
- Os nomes dos patos e personagens ficam em inglês, como no original.

## Instalação (Windows)

1. Baixe o `DuckLife9-PTBR-vX.Y.Z.zip` na aba **Releases** e extraia.
2. Feche o jogo.
3. Execute `Instalar-DuckLife9-PTBR.exe` e escolha **1 — Instalar**. Leva alguns minutos, porque um dos arquivos do jogo tem quase 1 GB.
4. Abra o jogo normalmente pela Steam.

O instalador encontra o jogo sozinho (biblioteca Steam); se não achar, ele pede a pasta que contém `Duck Life 9.exe`.

**Espaço em disco:** o instalador guarda uma cópia dos arquivos originais (cerca de 1,1 GB) em `_backup_ptbr`, dentro da pasta do jogo.

**Desinstalar:** rode o instalador de novo e escolha **2 — Restaurar**, ou use *Propriedades > Arquivos instalados > Verificar integridade* na Steam.

**Depois de uma atualização do jogo:** rode o instalador de novo. Ele percebe que a Steam trocou os arquivos e refaz o backup. Textos novos que a tradução ainda não tem aparecem em inglês.

### Aviso do Windows / antivírus

O `.exe` não é assinado digitalmente. O Windows SmartScreen pode mostrar "O Windows protegeu o computador": clique em **Mais informações > Executar assim mesmo**. Alguns antivírus marcam programas empacotados com PyInstaller por engano. Se preferir, use o código-fonte abaixo, que faz exatamente a mesma coisa.

## Rodando pelo código-fonte

Requer Python 3.11+ no Windows.

```bash
pip install -r requirements.txt
python instalar.py                 # menu interativo
python instalar.py instalar --jogo "C:\Program Files (x86)\Steam\steamapps\common\Duck Life 9 The Flock"
python instalar.py restaurar
```

Para gerar o `.exe`: `compilar.bat`.

## Como funciona

| Etapa | O que faz |
|---|---|
| Interface | O `data.unity3d` guarda os menus e os TextAssets de itens, tutoriais e notificações. O instalador troca os textos e remonta o arquivo em streaming, mexendo só nas partes alteradas. |
| Cenas | Troca os textos do `localgamescenes_*.bundle`. |
| Conteúdo | No `localgamecontent_*.bundle` (quase 1 GB): diálogos dos NPCs, textos de corrida e da loja e os acentos na fonte Nice Sugar. Também é remontado em streaming. |
| Código | Os textos do `Assembly-CSharp.dll` são trocados com o [Mono.Cecil](https://github.com/jbevain/cecil) (`dados/dll.ps1`). "Casa de X" e o nível ("Nv") ganham um ajuste de ordem. |

O texto original do jogo não é distribuído: a tradução usa o hash (SHA-1) de cada frase em inglês como chave, e os diálogos vêm inteiros em português, localizados pelo id de cada objeto. A única exceção é a lista de nomes exibidos ao passar o mouse (`dados/nomes.tsv`), que o jogo precisa receber em inglês para achar a tradução.

## Problemas conhecidos

- Textos desenhados em imagens e vídeos continuam em inglês.
- Alguns textos montados pelo código a partir de pedaços ("NOME - BANDO") podem ficar com a ordem estranha.
- Feita na build 2026.1111.1 da Steam.

## Créditos

- Criador: [kaua0f0m](https://kaua0f0m.github.io/duck-life-9.html)
- Tradução: Claude Code (Anthropic), com revisão do criador
- Jogo original: Wix Games
- Mono.Cecil: Jb Evain (licença MIT, `dados/Mono.Cecil-LICENSE.txt`)

Código do instalador: licença MIT (`LICENSE`). Textos traduzidos: CC BY-NC 4.0 (`LICENSE-TRADUCAO.txt`).

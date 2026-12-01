# Pipeline de export e QA

## Parâmetros canônicos

| Parâmetro | Valor |
|---|---|
| Engine | Playwright / Chromium |
| Viewport | 420×525 px |
| `device_scale_factor` | 2.5714 → saída 1080×1350 px |
| Espera após o load | 4000 ms (fontes + base64) |
| Espera por slide após `go(i)` | 450 ms |
| Alvo do screenshot | clip no retângulo do `.viewport` (`getBoundingClientRect`) |

Nunca capture o elemento do slide individual: o `translateX` do `.track` desloca o recorte.
Antes de capturar, o script zera margin e padding de `html, body` e esconde o chrome do Instagram,
a seta e a barra de progresso.

Instalação: `pip install -r requirements.txt` e `python -m playwright install chromium`.
Em ambientes com navegador pré-instalado, defina `PLAYWRIGHT_BROWSERS_PATH`.

## QA de layout (`export_slides.py`, antes do export)

Por slide, sobre os filhos de `.content`:

- base do conteúdo ≤ **478px** (zona segura inferior)
- topo do conteúdo ≥ **92px** quando o conteúdo é ancorado embaixo (não invade o logo)
- sem overflow horizontal (`scrollWidth > clientWidth + 1`)

Falha de QA bloqueia o export. `--skip-qa` exporta assim mesmo; use só com aval do João.
`--preview` grava também `preview.png`, o contact sheet dos slides para o gate de aprovação.

## QA de luminância dos fundos (`precompose_bg.py`)

Medido no **fundo**, na faixa onde o texto cai: y de 55% a 92% (linhas 743–1242 de 1350).

- média ≤ 48/255
- pixels claros ≤ 5% (pixel claro: luminância acima de 160/255)

## Pré-composição dos fundos (`precompose_bg.py`)

Placas geradas (GPT, Higgsfield) ou enviadas fora do padrão:

- corte em 4:5 ancorado no topo (a partir de y=0, não do centro), saída 1080×1350
- tinta bordô global de 0,07
- scrim radial no canto do logo: ~560×320 px, opacidade ~150/255
- scrim do rodapé: linhas de 90% a 100%, opacidade subindo até 140/255
- laço de segurança de luminância: até 6 passadas de 0,90 sobre a faixa de texto
- salva em JPEG qualidade 86

Placas da biblioteca padrão: `--padrao` apenas redimensiona e mede, sem scrim nem escurecimento.
Placas com logo à direita: `--logo dir`.

## QA de borda (`qa_png.py`, depois do export)

Lê as colunas x=0, 1, 1078 e 1079 de cada PNG e falha se aparecer o cinza do body (`#111111`),
sinal de recorte errado. Confere também o tamanho 1080×1350.

## Processamento de imagens enviadas

- Render de produto sobre branco: processável (flood fill de alpha a partir da borda, com erosão e
  blur gaussiano para tirar franja).
- Logos: nunca processadas.
- AVIF: `pip install pillow-avif-plugin`. WebP abre nativamente.
- Contact sheet sempre antes de mapear imagem para slide.

## PDF (quando pedido)

Playwright, `page.set_content()` com `wait_until="networkidle"` + 3500 ms, `page.pdf()` com
dimensões explícitas em mm e `print_background=True`.

# Gerador de carrossel — HATI Defense / @joaoururahy

Repositório do sistema de produção de carrosséis do João Ururahy. O núcleo é a skill em
`.claude/skills/carrossel-joao-hati/`. Para qualquer pedido de carrossel, roteiro, legenda, fundo,
identidade de perfil ou export, use a skill e siga o fluxo e os gates dela.

## Mapa

| Caminho | O que é |
|---|---|
| `.claude/skills/carrossel-joao-hati/SKILL.md` | Fluxo, gates e regras fixas |
| `.claude/skills/carrossel-joao-hati/references/` | Marca, editorial, perfis, slides, formatos de imagem, geração de imagens, export |
| `.claude/skills/carrossel-joao-hati/scripts/` | Painel, auto-detecção, geração, pré-composição, build, export, QA |
| `.claude/skills/carrossel-joao-hati/assets/` | Logos, avatar, fundo de reserva, biblioteca de placas (`fundos/`) |
| `perfis/<id>/` | Identidade de cada perfil: `perfil.json`, logo, avatar |
| `carrosseis/AAAA-MM-DD-slug/` | Um carrossel por pasta: roteiro, imagens, HTML, PNGs, legenda |
| `docs/` | Brand config original em PDF |

## Como trabalhar aqui

- Fale em português. O João é terso: resposta curta, execução direta, sem comentário editorial não pedido.
- Itens para ele decidir: pergunte um por vez na conversa.
- Ao classificar risco ou confiança (✅ / ⚠ / ❌), o motivo acompanha cada item.
- O fact-check é sugestão: informe e deixe ele decidir.
- Gates que não se pulam: roteiro aprovado antes do build; pergunta de imagens de conteúdo antes do
  build; preview aprovado antes do export; custo informado antes de gerar imagem.
- Logos nunca são processadas.
- Chave de API só em variável de ambiente ou `.env`. Nunca no repositório.

## Comandos

```bash
pip install -r requirements.txt && python -m playwright install chromium

SK=.claude/skills/carrossel-joao-hati
python $SK/scripts/painel.py                                   # painel de identidade
python $SK/scripts/detect_brand.py --url https://site.com      # auto-detecção
python $SK/scripts/build_carousel.py carrosseis/<pasta>/roteiro.json
python $SK/scripts/export_slides.py carrosseis/<pasta>/carrossel.html --out carrosseis/<pasta>/png --preview
python $SK/scripts/qa_png.py carrosseis/<pasta>/png
python tests/smoke.py                                          # teste de ponta a ponta
```

## Evoluindo o sistema

- Regra nova de marca ou de editorial entra no arquivo de `references/` correspondente, não só na conversa.
- Layout ou componente novo entra em `scripts/build_carousel.py` como campo do `roteiro.json` e é
  documentado em `references/slide-system.md`.
- Integração nova (conector, publicação, fonte de pauta) ganha um arquivo em `references/` dizendo
  quando usar, o passo a passo e os gates, e uma linha no fluxo do `SKILL.md`.
- Depois de mexer em script, rode `python tests/smoke.py`.
- Mantenha o `SKILL.md` curto: detalhe vai para `references/`.

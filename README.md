# Gerador de carrossel — HATI Defense / @joaoururahy

Sistema de produção de carrosséis (Instagram e LinkedIn) como skill do Claude Code: roteiro,
identidade por perfil, geração de imagens, HTML com preview, QA e PNGs em 1080×1350.

## Começar

```bash
pip install -r requirements.txt
python -m playwright install chromium
claude            # abra o Claude Code nesta pasta
```

No Claude Code, peça: "monta um carrossel sobre X para o Instagram". A skill conduz o fluxo:
perfil → fact-check (sugestão) → roteiro → fundos/imagens → imagens de conteúdo → HTML → QA →
preview → export → legenda.

## Painel de identidade

```bash
python .claude/skills/carrossel-joao-hati/scripts/painel.py
```

Abre em `http://127.0.0.1:8765`. Edita logo, @usuario, fontes, paleta e gerador de imagens de cada
perfil, com prévia. A auto-detecção preenche os campos a partir da URL do site ou de um print.
Os perfis ficam em `perfis/<id>/perfil.json`.

## Geração de imagens

Fundos dos slides e imagem principal do slide 1, por um de dois geradores (escolha no painel):

- **Higgsfield** — pelo conector MCP no Claude Code. Confira com `/mcp` que está ativo.
- **API do GPT** — `export OPENAI_API_KEY=sk-...` e a skill roda `scripts/gerar_imagens.py`.

## Biblioteca de fundos padrão

Copie as 16 placas (`fundo-01-artico-globo.png` … `fundo-16-kimono-rio-drone-hud.png`) para
`.claude/skills/carrossel-joao-hati/assets/fundos/`. O catálogo está em
`references/fundos-padrao.md`.

## Estrutura

```
.claude/skills/carrossel-joao-hati/   skill: SKILL.md, references/, scripts/, assets/
perfis/                               identidade de cada perfil
carrosseis/                           um carrossel por pasta
tests/smoke.py                        teste de ponta a ponta
docs/                                 brand config original
CLAUDE.md                             instruções do repositório para o Claude Code
```

## Próximas integrações (ideias)

- Publicação e agendamento (Buffer) a partir da pasta do carrossel.
- Canva: enviar os PNGs ou montar o design a partir do roteiro.
- Google Drive: arquivar cada carrossel aprovado.
- Pauta automática: notícia → fact-check → roteiro sugerido.

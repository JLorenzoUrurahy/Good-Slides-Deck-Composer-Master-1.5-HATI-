---
name: carrossel-joao-hati
description: Sistema de produção de carrosséis do Instagram e do LinkedIn para HATI Defense / João Ururahy (@joaoururahy) e para qualquer perfil cadastrado no painel de identidade — análise tática, defesa, drones, C-UAS, geopolítica, segurança pública e BJJ. Cobre fact-check como sugestão, roteiro slide a slide, identidade por perfil (logo, @, fontes, paleta, com auto-detecção por URL ou print), geração de fundos e da imagem do slide 1 pelo Higgsfield ou pela API do GPT, build do HTML autocontido com frame do Instagram, QA e export dos PNGs em 1080x1350. Use SEMPRE que o pedido for carrossel, carousel, post do Instagram ou do LinkedIn, slides, roteiro de carrossel, "transforma essa notícia em post", gerar fundos, criar ou editar a identidade de um perfil, ou reexportar PNGs de um HTML aprovado — mesmo que a marca HATI não seja citada.
---

# Carrossel João Ururahy / HATI Defense

Produz carrosséis do roteiro ao PNG final em 1080×1350 px, com a identidade do perfil escolhido.
Linha editorial dos perfis de fábrica: **"Análise tática. Sem achismo."**

Caminhos de `references/`, `scripts/` e `assets/` são relativos à pasta desta skill.
Perfis ficam em `perfis/<id>/` e cada carrossel em `carrosseis/AAAA-MM-DD-slug/`, na raiz do repositório.

## Fluxo de trabalho

Os gates existem porque o João revisa e redireciona. Entre os gates, execute com autonomia.

1. **Perfil.** Identifique o perfil de destino (`joao-instagram`, `hati-linkedin` ou outro em
   `perfis/`). Se o pedido não disser, pergunte. Perfil novo ou mudança de identidade: painel ou
   auto-detecção, ver `references/perfis-e-painel.md`. Padrão de conteúdo de cada perfil:
   `references/perfis-padrao.md`.
2. **Fact-check, como sugestão.** Confira datas, nomes, números e atribuições do material de origem
   e entregue os achados como sugestões (✅ / ⚠ / ❌, com o motivo). O João decide o que aplicar;
   o que ele mantiver, fica. Não bloqueia o roteiro. Ver `references/editorial.md`.
3. **Roteiro** slide a slide (tag, headline, corpo, fundo sugerido, imagem sugerida).
4. **GATE 1 — roteiro aprovado.** Nada de HTML antes disso.
5. **Fundos e imagem do slide 1.** Pergunte: "Placas padrão, placas que você envia, ou gero as
   imagens?" Se for gerar, use o gerador do perfil (Higgsfield ou API do GPT), salvo pedido
   diferente.
   - padrão → `references/fundos-padrao.md`
   - enviadas → aguarde, gere o contact sheet e proponha o mapeamento
   - geradas → `references/geracao-imagens.md`. No gate de custo, ofereça sempre as três opções:
     **todas**, **capa + uma placa padrão para os slides seguintes**, ou **só os prompts**.
6. **GATE 2 — imagens de conteúdo.** Pergunte exatamente:
   "Tem imagem de conteúdo pra entrar além dos fundos? Foto de operação, print, produto, documento,
   gráfico, retrato. Se tiver, manda com uma linha dizendo o que é cada uma e em qual slide entra.
   Se não tiver, confirma que sigo só com os fundos."
   Não pule este gate, mesmo com roteiro aprovado. Se vierem imagens sem destino, gere o contact
   sheet e proponha imagem → slide → formato. Ver `references/formatos-imagem.md`.
7. **Build do HTML** autocontido (assets em base64): escreva o `roteiro.json` e rode
   `scripts/build_carousel.py`. Ver `references/slide-system.md`.
8. **QA** de layout, de luminância dos fundos e de borda. Ver `references/export-pipeline.md`.
9. **GATE 3 — preview aprovado.** Mostre o contact sheet dos slides renderizados. Só então exporte.
10. **Export** dos PNGs e **legenda** no padrão do perfil.

O João é terso e direto. Aplique correções na hora, sem explicação longa. Quando houver itens para
ele decidir, pergunte um por vez na conversa em vez de mandá-lo ler um documento. Se ele pedir só a
legenda ou só o roteiro, entregue só isso. Aprovação de uma palavra ("De pé", "Ok", "Perfeito")
libera o próximo passo; crítica curta ("tá horrível") pede refazer, não ajustar.

## Regras fixas

- **Roteiro aprovado antes de qualquer build.**
- **Todos os slides em fundo escuro.** Sem alternância claro/escuro, sem fundo claro.
- **Logo em todos os slides**, do arquivo nativo do perfil. Nunca filtro CSS, remoção de fundo ou recorte.
- **Nenhum texto sobre rosto visível**, em nenhum formato. Corte fechado no rosto vai para a reserva.
- **Nenhum texto sobre imagem de conteúdo.** O bloco de imagem é área reservada.
- **Sem notoriedade:** nome de atirador ou agressor fica fora dos slides por padrão.
- **Imagem de terceiro** (print de outra conta, foto de imprensa, arte editorial alheia) não é
  embutida. Avise e reconstrua a informação no padrão do perfil.
- **Pessoas contidas ou agredidas** (sobretudo possíveis menores) não são embutidas.
- **Imagem gerada é ilustração**, nunca apresentada como foto do fato; sem rosto de pessoa real.
- **Infográfico ganha slide próprio**, nunca vira fundo.
- **Legenda com no máximo 5 hashtags**, salvo pedido diferente.

## Scripts

| Script | Função |
|---|---|
| `scripts/painel.py` | Painel local de identidade: logo, @, fontes, paleta, gerador, auto-detecção |
| `scripts/detect_brand.py` | Auto-detecção de identidade por URL do site ou por print |
| `scripts/gerar_imagens.py` | Fundos e imagem do slide 1 pela API do GPT (o Higgsfield vai pelo conector) |
| `scripts/contact_sheet.py` | Contact sheet rotulado (nome, dimensões, luminância) de uma pasta |
| `scripts/precompose_bg.py` | Placas de fundo em 1080×1350 com luminância garantida na faixa de texto |
| `scripts/build_carousel.py` | HTML autocontido a partir do `roteiro.json` e do perfil |
| `scripts/export_slides.py` | QA de layout e export dos PNGs em 1080×1350 |
| `scripts/qa_png.py` | QA de tamanho e de borda dos PNGs exportados |

Sequência típica, a partir da raiz do repositório:

```bash
SK=.claude/skills/carrossel-joao-hati
D=carrosseis/2026-12-01-tema
python $SK/scripts/gerar_imagens.py $D/imagens.json            # só se o gerador for a API do GPT
python $SK/scripts/precompose_bg.py $D/fundos-brutos --out $D/fundos
python $SK/scripts/build_carousel.py $D/roteiro.json
python $SK/scripts/export_slides.py $D/carrossel.html --out $D/png --preview
python $SK/scripts/qa_png.py $D/png
```

O `build_carousel.py` cobre os layouts padrão. Quando um slide pedir algo fora deles, estenda o
script (o próximo carrossel herda) em vez de editar o HTML na mão.

## Marcas secundárias

OSSA Culture (@ossa.culture.bjj), NorixGlobal e qualquer outra marca entram como perfil novo:
crie no painel ou por auto-detecção e siga o mesmo fluxo e os mesmos gates.

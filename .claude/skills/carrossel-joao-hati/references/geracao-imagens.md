# Geração de imagens — Higgsfield ou API do GPT

Dois usos:

- **Fundo de slide** (`tipo: fundo`): placa vertical 4:5, uma por slide que precise de fundo novo.
- **Imagem principal do slide 1** (`tipo: hero`): imagem horizontal que entra no card de topo do
  hero (`imagem.formato: card-topo`, headline em 31px).

O gerador padrão de cada perfil está em `perfil.json` → `gerador_imagens`
(`higgsfield`, `openai` ou `nenhum`) e é editado no painel. O João pode pedir o outro a qualquer hora.

## Plano de imagens

Antes de gerar, escreva `imagens.json` na pasta do carrossel. Serve para os dois geradores.

```json
{
  "perfil": "joao-instagram",
  "imagens": [
    {"arquivo": "img/hero.png", "tipo": "hero", "sujeito": "police drone hovering over Rio de Janeiro at night"},
    {"arquivo": "fundos-brutos/slide-02.png", "tipo": "fundo", "sujeito": "counter-drone radar array on a rooftop"}
  ]
}
```

`sujeito` (em inglês) entra no modelo de prompt abaixo. `prompt` substitui o modelo inteiro.

## Gates

1. **Custo.** Nunca gere antes de oferecer. Diga o preço unitário, o saldo atual e ofereça
   **sempre estas três opções**, com o custo de cada uma:

   | Opção | O que gera | Custo |
   |---|---|---|
   | 1) Todas | uma imagem para cada item do `imagens.json` | unitário × nº de imagens |
   | 2) Capa + placa padrão | só a imagem do slide 1 (ou a placa de capa) e **uma** placa que se repete nos slides seguintes | unitário × 2 |
   | 3) Só os prompts | nada é gerado; o `imagens.json` fica escrito com os prompts prontos | 0 |

   Na opção 2, diga quais duas imagens entram e qual placa vai se repetir. Se o João não escolher,
   pergunte de novo com as três; não decida por ele e não gere "só para mostrar".
   Só gere depois do "ok", e gere exatamente a opção escolhida.
2. **Aprovação.** Depois de gerar e pré-compor, mostre o contact sheet com o mapeamento
   imagem → slide. Para trocar, pergunte uma por vez. Imagem reprovada: ajuste o sujeito e gere de
   novo, avisando o custo adicional.

## Opção A — Higgsfield (conector MCP)

Quem chama é o Claude, pelo conector. Confira com `/mcp` que ele está ativo. As ferramentas
aparecem como `generate_image`, `generate_image_batch`, `estimate_image_cost`, `models_explore`
e `jobs_wait` (o prefixo depende de como o conector foi registrado). Sem o conector, diga isso em
uma linha e ofereça a API do GPT ou as placas padrão.

1. Modelo: `models_explore` com `action: "list"`, `type: "image"`; use o primeiro da lista, salvo
   pedido por outro. Confirme que ele aceita as proporções abaixo.
2. Parâmetros: fundo com `aspect_ratio: "4:5"`; hero com `aspect_ratio: "16:9"`;
   `resolution: "2k"`; qualidade média.
3. Custo: `estimate_image_cost` com os mesmos parâmetros, vezes o número de imagens.
   Referência medida em 01/12/2026: 1,75 crédito por placa 4:5, 2k, qualidade média, no modelo padrão.
   Não use gerações gratuitas ou ilimitadas da conta sem o João pedir.
4. Geração: `generate_image_batch`, um item por imagem. Para variações da mesma imagem,
   `generate_image` com `count` de 2 a 4.
5. Espera: `jobs_wait` em grupos de até 12 jobs.
6. Download de cada resultado para o caminho `arquivo` do plano.

O prompt é o mesmo modelo do script: rode `python scripts/gerar_imagens.py imagens.json --dry-run`
para obter os prompts prontos e use-os nas chamadas do conector.

## Opção B — API do GPT

```bash
export OPENAI_API_KEY=sk-...
python scripts/gerar_imagens.py carrosseis/<pasta>/imagens.json
```

- Modelo padrão `gpt-image-1`, qualidade `medium`; troque por `OPENAI_IMAGE_MODEL` e
  `OPENAI_IMAGE_QUALITY`.
- Fundo sai em 1024×1536 e é cortado para 4:5 na pré-composição. Hero sai em 1536×1024.
- A chave nunca vai para o repositório: fica em variável de ambiente ou em `.env` (ignorado pelo git).
- Sem a chave, o script para e avisa. Não troque de gerador por conta própria; pergunte.
- Custo: confira a tabela de preços atual da OpenAI para o modelo e a qualidade usados antes de
  informar o valor ao João.

## Depois de gerar (os dois geradores)

```bash
python scripts/precompose_bg.py carrosseis/<pasta>/fundos-brutos --out carrosseis/<pasta>/fundos
python scripts/contact_sheet.py carrosseis/<pasta>/fundos --out carrosseis/<pasta>/contact-fundos.png
```

- Só os **fundos** passam pela pré-composição (corte 4:5 pelo topo, scrims, tinta da marca,
  luminância). Perfil com outra primária: `--tinta "#RRGGBB"`.
- A imagem **hero** entra como está no card de topo; o `object-fit: cover` faz o corte 16:9.
  Use `imagem.posicao` para ancorar o sujeito.

## Modelo de prompt

Sempre em inglês. A estética conversa com a biblioteca padrão (preto e dourado).

Fundo:

```
Dark cinematic editorial background plate, vertical. Near-black base with restrained metallic gold
accents and a faint tint of {primária do perfil}. Subject: {sujeito}. Composition: the subject sits
in the upper right and along the bottom edge; the center and the lower-middle of the frame are
clean, dark, low-detail negative space reserved for text. The top-left corner is dark and empty.
Low-key lighting, fine detail only at the edges. Photorealistic, premium, analytical mood.
No text, no letters, no numbers, no watermark, no logos, no user interface, no people's faces.
```

Hero:

```
Cinematic editorial photograph, horizontal 3:2, to be cropped to a wide 16:9 card.
Subject: {sujeito}. Subject centered with safe margins on all sides. Dark, low-key lighting with
restrained metallic gold highlights and a faint tint of {primária do perfil}.
No text, no letters, no numbers, no watermark, no logos, no user interface,
no identifiable real person, no visible faces.
```

## Regras

- **Centro e faixa inferior do fundo limpos.** O texto cai entre 55% e 92% da altura.
- **Canto superior esquerdo vazio**, onde entra o logo. Se o sujeito ocupar esse canto, registre
  `"logo": "dir"` no slide e rode a pré-composição com `--logo dir`.
- **Sem texto na imagem.** Todo texto é do HTML.
- **Sem rosto e sem pessoa real identificável.** Silhueta ou figura de costas é aceitável.
- **Sem logo ou marca de terceiro**, sem emblema real de corporação policial ou militar.
- **Bandeira e geografia coerentes** com o tema. Mapa e bandeira gerados por IA erram com
  frequência: confira no contact sheet e descarte o que estiver errado.
- **Imagem gerada é ilustração.** Nunca é apresentada como foto do fato noticiado. Evidência
  (foto, print, documento) continua vindo do João, nos formatos de `formatos-imagem.md`.
- Fundo que não passa no QA de luminância depois da pré-composição: gere outro com
  "darker center, less detail in the lower half" em vez de escurecer mais.

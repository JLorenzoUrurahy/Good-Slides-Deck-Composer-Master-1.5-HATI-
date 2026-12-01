# Sistema de slides

## Formato

- 4:5. Layout base **420×525 px**, exportado em 1080×1350 px.
- `.ig-frame` com exatamente **420px** de largura.
- Cada slide é `#slide-0`, `#slide-1`, …, autocontido.
- HTML autocontido: todos os assets em base64.
- HTML sempre gerado por Python (`scripts/build_carousel.py`), nunca por shell script.
- `min-width:0` em todo contêiner flex e nos filhos diretos, para o texto não estourar no Chromium.

## Presente em todos os slides

1. Fundo escuro (placa) com overlay leve
2. Logo (60px; 48px no hero; 36px no CTA)
3. Rodapé `@joaoururahy · HatiDefense.com`
4. Barra de progresso na base (100% no último) — só no preview
5. Seta de swipe na borda direita, menos no último — só no preview

Zona segura: o conteúdo termina até **478px** e não invade a área do logo (acima de 92px).

## Sequência padrão (5 a 10 slides)

| # | Tipo no roteiro | Função |
|---|---|---|
| 1 | `hero` | Gancho que trava o scroll |
| 2 | `conteudo` | Contexto: o que aconteceu, com fonte |
| 3 | `conteudo` | O problema |
| 4 | `conteudo` | Dados, números, diferenciais |
| 5 | `conteudo` | Análise tática |
| 6 | `leitura` | Leitura operacional — voz do João, visualmente distinta |
| 7 | `fontes` | Atribuição |
| 8 | `cta` | Tagline + chamada. Sem seta, barra a 100% |

Adapte ao tema. Não muda: gancho forte no 1, fontes antes do fim, CTA no último.

## roteiro.json

Arquivo que o `build_carousel.py` lê. Caminhos de imagem são relativos ao próprio JSON.

```json
{
  "perfil": "instagram-joao",
  "handle": "joaoururahy",
  "rodape": "@joaoururahy · HatiDefense.com",
  "legenda": "Texto da legenda para o preview.",
  "slides": [
    {
      "tipo": "hero",
      "tag": "C-UAS",
      "titulo": "Headline do gancho",
      "texto": "Linha de apoio.",
      "fundo": "fundos/slide-01.jpg",
      "logo": "esq"
    },
    {
      "tipo": "conteudo",
      "tag": "CONTEXTO",
      "titulo": "O que aconteceu",
      "texto": "Parágrafo um.\n\nParágrafo dois com **destaque**.",
      "itens": ["Ponto um", "Ponto dois"],
      "numerado": true,
      "fundo": "fundos/slide-02.jpg",
      "overlay": "dark",
      "imagem": {
        "formato": "card-topo",
        "arquivos": ["img/foto.jpg"],
        "legendas": ["Legenda da foto"],
        "posicao": "center 30%"
      }
    },
    { "tipo": "leitura", "titulo": "Leitura operacional", "texto": "Análise do João." },
    { "tipo": "fontes", "titulo": "Fontes", "itens": ["Veículo, data", "Documento, data"] },
    { "tipo": "cta", "titulo": "Chamada", "texto": "Apoio.", "botao": "Link na bio" }
  ]
}
```

Campos por slide:

| Campo | Valores |
|---|---|
| `tipo` | `hero`, `conteudo`, `leitura`, `fontes`, `cta` |
| `tag` | rótulo curto em caixa alta |
| `titulo`, `texto` | `**negrito**` vira destaque; linha em branco separa parágrafos |
| `itens`, `numerado` | lista com marcador ou numerada |
| `fundo` | caminho da placa; sem ele, usa `assets/fundo-tatico.png` |
| `posicao_fundo` | `background-position` do slide (ex.: `center top`) para ancorar o sujeito |
| `overlay` | `dark` (padrão), `heavy`, `brand`, `none` |
| `logo` | `esq` (padrão) ou `dir` |
| `imagem` | `formato`: `card-topo`, `faixa`, `dupla`, `split`, `tira`; `arquivos`; `legendas`; `posicao` |

## Componentes

- **Tag** — Montserrat 700, 10px, tracking 2.5px, uppercase, borda 1px `#723030`
- **Lista** — marcador em `#9E5555`; numerada com número Montserrat 300 26px
- **Bloco leitura** — barra lateral bordô de 3px, avatar e assinatura "João Ururahy"
- **Fontes** — lista em 12px, cinza
- **Botão de CTA** — gradiente de marca, Montserrat 800

Componente novo (strikethrough pill, data callout, quote box) entra no `build_carousel.py` como
campo novo do slide, com a regra documentada aqui.

## Frame do Instagram (só preview)

Não entra nos PNGs. Classes que o export esconde:
`.ig-header`, `.ig-ind`, `.ig-act`, `.ig-cap`, `.nav`, `.swipe`, `.prog`.
Dots padrão, nunca em disposição que lembre pentagrama.

## Navegação

O HTML expõe `go(i)` global, que move o `.track` para o slide `i`. O export depende dela.

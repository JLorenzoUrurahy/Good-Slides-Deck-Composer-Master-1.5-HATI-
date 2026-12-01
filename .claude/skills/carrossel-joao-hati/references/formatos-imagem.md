# Imagens de conteúdo — formatos de encaixe

Imagem de conteúdo é tudo que não é fundo: foto de operação, print, produto, documento, gráfico,
retrato. Quem escolhe o formato é você, não o João.

## Escolha do formato, nesta ordem

1. Rosto em close ou plano médio → **card de topo** ou **split lateral**. Nunca full-bleed.
2. Imagem vertical (altura > largura) → **split lateral**
3. Imagem horizontal larga (mais que 16:9) → **faixa**
4. Duas imagens que se comparam → **dupla**
5. Três ou quatro em sequência ou cronologia → **tira de evidência**
6. Imagem única que precisa ser vista inteira → **card de topo**
7. Textura, ambiente, cena sem detalhe crítico → full-bleed (entra como fundo normal)

Se o corpo de texto for longo, reduza a altura do bloco de imagem antes de reduzir a fonte.
Se não couber com legibilidade, mova a imagem para outro slide e avise. Nunca texto abaixo de 12px,
nunca estourar a zona segura.

## Especificação

No `roteiro.json`, cada formato é o campo `imagem.formato` do slide.

**Card de topo** (`card-topo`)
- `position:absolute; top:92px; left:30px; right:30px; height:196px`
- `border-radius:6px; border:1px solid rgba(158,85,85,.35); box-shadow:0 10px 26px rgba(0,0,0,.6)`
- `img` com `object-fit:cover`
- Legenda opcional na base, sobre gradiente para `rgba(5,3,3,.9)`, 9.5px, uppercase, letter-spacing 1.6px
- Headline cai para 24px com o card ativo (31px no slide 1, o hero)

**Faixa** (`faixa`)
- `margin:12px -30px 0` (sangria total); `height:132px; object-fit:cover`
- Crédito abaixo em 10px uppercase, letter-spacing 1.4px, cor `rgba(217,217,217,.6)`

**Dupla** (`dupla`)
- `display:flex; gap:10px`; cada `figure` com `flex:1; min-width:0`
- `img` com `height:150px; border-radius:5px; border:1px solid rgba(158,85,85,.35)`
- `figcaption` 9.5px, uppercase, letter-spacing 1.8px, cor `#9E5555`, peso 700

**Split lateral** (`split`)
- `.split` com `position:absolute; inset:0; display:flex`
- Coluna de texto `flex:1`, `padding:100px 18px 56px 30px`, `justify-content:flex-end`
- Coluna de imagem `flex:0 0 168px`, `object-fit:cover`
- Degradê na emenda: `linear-gradient(to right, rgba(5,3,3,.95), transparent 42%)`

**Tira de evidência** (`tira`)
- `display:flex; gap:8px`; 3 ou 4 `figure` com `flex:1; min-width:0`
- `img` com `height:104px; border-radius:4px; border:1px solid rgba(158,85,85,.3)`
- `figcaption` numerada "01 · rótulo", 9px, uppercase, letter-spacing 1.4px, `#9E5555`

## Regras fixas

- Nenhum texto por cima de imagem de conteúdo. O texto começa depois do bloco.
- Nenhum texto sobre rosto visível.
- Imagem de terceiro não é embutida: avise e reconstrua a informação no padrão HATI.
- Toda imagem de conteúdo entra em base64 no HTML.
- O QA de luminância mede apenas a faixa de 55% a 92% do **fundo**.

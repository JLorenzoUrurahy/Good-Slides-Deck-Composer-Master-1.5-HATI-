# Brand config — João Ururahy / HATI Defense (@joaoururahy)

Identidade dos perfis de fábrica (`joao-instagram` e `hati-linkedin`). Os valores em uso ficam em
`perfis/<id>/perfil.json` e são editados no painel (`perfis-e-painel.md`); este arquivo documenta
o padrão e as regras de uso. Em conflito com padrões genéricos de carrossel, este arquivo vence.
O PDF original do brand config está em `docs/` na raiz do repositório.

## Assets

| Arquivo | Uso |
|---|---|
| `assets/logo-hati-branca.svg` | Assinatura + @joaoururahy. Fundo escuro (o padrão). |
| `assets/logo-hati-preta.svg` | Fundo claro. Não é usada nos carrosséis; fica para outros materiais. |
| `assets/avatar-joao.png` | Bolinha do frame do Instagram no preview. |
| `assets/fundo-tatico.png` | Mesa de operações, binóculos, mapa-múndi. Fundo de reserva. |
| `assets/fundos/` | Biblioteca de placas padrão. Ver `fundos-padrao.md`. |

## Logo

- Sempre o arquivo nativo, SVG de preferência. Nunca filtro CSS (brightness, invert, contrast),
  remoção de fundo, recorte ou qualquer reprocessamento.
- Presente em **todos** os slides.
- Altura: 60px padrão, 48px no hero, 36px no CTA.
- Posição padrão: canto superior esquerdo (`top:26px; left:30px`).
- Quando o canto superior esquerdo do fundo tem elemento visual (radar, bandeira, drone, kimono),
  o logo vai para o canto superior direito (`top:26px; right:30px`), só naquele slide.
- Os SVGs têm fundo transparente. Se um visualizador mostrar fundo preto, é artefato de renderização.

## Paleta

```
PRIMARY : #723030   Deep Bordeaux, acento principal
ACCENT  : #9E5555   acento secundário, tags, legendas de imagem
DARK    : #4A1E1E   âncora de gradiente
BG      : #0A0606   near-black com tinta de marca
GOLD    : #F2C94C   alerta e destaque pontual
GRAY    : #D9D9D9   corpo de texto sobre escuro
```

Gradiente de marca: `linear-gradient(165deg, #4A1E1E 0%, #723030 50%, #9E5555 100%)`

## Overlays

Os overlays em CSS ficam leves. O escurecimento pesado, quando necessário, é feito na
pré-composição do fundo (`scripts/precompose_bg.py`), não no CSS.

```css
.overlay-dark  { background: rgba(5,3,3,.16); }
.overlay-heavy { background: rgba(5,3,3,.24); }
.overlay-brand { background: linear-gradient(165deg, rgba(74,30,30,.34), rgba(114,48,48,.22) 50%, rgba(158,85,85,.14)); }
```

O fundo deve ficar visivelmente presente. Overlay serve à legibilidade, não cobre a imagem.

## Tipografia

Google Fonts: Montserrat (300/700/800/900) + Inter (400/500).

| Elemento | Spec |
|---|---|
| Headline | Montserrat 800–900, letter-spacing −0.5px, 28–34px |
| Corpo | Inter 400, 14px, line-height 1.55 |
| Tag | Montserrat 700, 10px, letter-spacing 2.5px, uppercase |
| Número de etapa | Montserrat 300, 26px |
| Texto pequeno | Inter 400, 11–12px. Nunca abaixo de 12px em corpo de texto. |

## Tom de voz

- Direto, técnico, de autoridade. Frases curtas e declarativas.
- Texto denso e bem amarrado em fonte; o João rejeita cópia rala ou dispersa.
- Pontos analíticos numerados; a manchete fica separada do detalhe operacional.
- No máximo 1 ou 2 emojis por legenda.

## Estilo visual

- Cinematográfico e realista: operacional, urbano, noturno. Preto com dourado nas placas padrão.
- Sem selfie, sem estética lifestyle.
- Temas: operações, drones, ambiente urbano tático, proteção executiva, inteligência e tecnologia, BJJ.

## Rodapé e CTA

- Rodapé de todo slide: `@joaoururahy · HatiDefense.com`
- Tagline do slide de CTA: *Análise tática. Sem achismo.*
- URL nunca aparece por extenso como link clicável no slide; o CTA manda para o link na bio.
- O destino do CTA depende do perfil. Ver `perfis-padrao.md`.

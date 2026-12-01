# Perfis de identidade e painel

A identidade de cada perfil (logo, @usuario, fontes, paleta, rodapé, gerador de imagens) fica em
`perfis/<id>/perfil.json` na raiz do repositório, com `logo.*` e `avatar.*` na mesma pasta.
O `build_carousel.py` lê tudo dali; nada de marca é fixo no código.

Perfis de fábrica: `joao-instagram` (PT-BR) e `hati-linkedin` (inglês).

## Painel

```bash
python scripts/painel.py            # abre http://127.0.0.1:8765
```

No painel dá para: criar e trocar de perfil, enviar logo e avatar, escolher fontes (combinações
prontas ou qualquer Google Font), editar as seis cores, derivar a paleta a partir da primária,
escolher o gerador de imagens e ver a prévia de um slide. Só escuta em 127.0.0.1.

Quando o João pedir para mudar a identidade de um perfil, ofereça abrir o painel. Se ele ditar a
mudança na conversa ("troca a primária para #1F3A5F"), edite o `perfil.json` direto.

## Auto-detecção

Pelo painel (campo de URL ou botão de print) ou pelo terminal:

```bash
python scripts/detect_brand.py --url https://site.com
python scripts/detect_brand.py --print captura.png
```

| Origem | O que sai |
|---|---|
| URL do site | nome, @ do Instagram, paleta, fontes, logo |
| Print | só a paleta |

Como funciona pela URL: lê o HTML e as folhas de estilo; conta as cores; dá peso a variáveis
nomeadas (`--primary`, `--accent`, inclusive o trio HSL do shadcn/Tailwind, comum em Lovable e v0)
e ao `theme-color`; pega as fontes do link do Google Fonts e das regras de `h1`/`body`; procura
`<img>` com "logo", depois o ícone do site; e o @ em links para instagram.com.

A detecção é **sugestão**: os campos voltam preenchidos para conferir antes de salvar.
Limites conhecidos:

- Site que monta tudo por JavaScript sem CSS externo devolve pouca coisa. Use o print.
- O logo detectado pode ser a versão para fundo claro ou só o ícone. O carrossel é em fundo
  escuro: confira e, se preciso, envie o arquivo certo.
- Fonte detectada que não existe no Google Fonts não carrega; troque pela mais próxima.

Quando o print chega **na conversa** (e não no painel), olhe a imagem você mesmo: leia @, nome e
estilo de fonte direto do print, rode `detect_brand.py --print` para as cores e grave o
`perfil.json`. Peça o arquivo do logo, porque recorte de print não serve como logo.

## Campos do perfil.json

| Campo | Uso |
|---|---|
| `id` | nome da pasta; minúsculas, números e hífen |
| `nome`, `handle`, `site` | marca, @ sem arroba, site |
| `idioma` | `pt-BR`, `en`, `es` — idioma do roteiro e da legenda |
| `rodape` | rodapé de todo slide |
| `tagline` | linha do slide de CTA |
| `assinatura` | assinatura do slide de leitura pessoal |
| `cta_fixo` | CTA obrigatório da legenda, quando o perfil tem um |
| `logo`, `avatar` | arquivos na pasta do perfil |
| `fontes.titulo`, `fontes.corpo` | nomes do Google Fonts |
| `cores` | `primaria`, `acento`, `escura`, `fundo`, `ouro`, `cinza` |
| `gerador_imagens` | `higgsfield`, `openai` ou `nenhum` |

O logo entra sempre como arquivo nativo, sem filtro, recorte ou remoção de fundo.

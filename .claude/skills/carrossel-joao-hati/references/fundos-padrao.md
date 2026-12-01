# Biblioteca de fundos padrão

Definida por João em 11/11/2026. São 16 placas escuras (preto + dourado), 1122×1402 px, já em 4:5.
Ficam em `assets/fundos/`, nomeadas `fundo-NN-nome.png`.

Se a pasta `assets/fundos/` estiver vazia, as placas ainda não foram copiadas para o repositório:
avise o João e siga com placas enviadas, com imagens geradas (`geracao-imagens.md`) ou com `assets/fundo-tatico.png`.

## Como usar

- O fundo de cada slide sai desta biblioteca, escolhido pelo tema do slide.
- Proporção já é 4:5: apenas redimensionar para 1080×1350, sem corte e sem escurecimento
  (`scripts/precompose_bg.py --padrao`).
- Todas passam no QA de luminância sem escurecimento extra (faixa 55%–92%: média entre 19 e 34 de
  255, limite 48; pixels claros abaixo de 3%, limite 5%).
- A área limpa para texto é o centro. Os elementos ficam na base e nos cantos: confira o canto do
  logo e o rodapé de cada placa.
- Varie as placas dentro do mesmo carrossel; não repita a mesma em slides seguidos.
- Tema sem placa correspondente: gere uma (`geracao-imagens.md`) ou peça placa nova.

## Catálogo

| Arquivo | O que mostra | Temas | Cantos ocupados |
|---|---|---|---|
| fundo-01-artico-globo | Globo do Ártico/Groenlândia, gelo | Ártico, rotas polares, disputa por recursos | sup. esq. (linhas), base |
| fundo-02-oriente-medio-petroleo | Relevo do Oriente Médio, plataformas e tanque | Petróleo, energia, Golfo, Mar Vermelho | sup. esq., base |
| fundo-03-diplomacia-bandeiras | Bandeiras, mapa-múndi, prédio institucional | Diplomacia, ONU, sanções, organismos | base; filetes dourados no topo e na base |
| fundo-04-rotas-maritimas-navio | África/Europa/Ásia com rotas, porta-contêiner | Comércio marítimo, logística, cadeias de suprimento | sup. esq. (bússola), base |
| fundo-05-globo-eurasia-africa | Globo dourado Europa/África/Ásia | Geopolítica geral, análise global | inf. esq., lateral direita |
| fundo-06-rio-noturno-arcos | Rio à noite, Pão de Açúcar, Cristo, Arcos | Segurança pública RJ, Rio | sup. esq. (arcos), base |
| fundo-07-abstrato-marmore-moldura | Mármore, planos geométricos, moldura | Neutro: capa, CTA, institucional HATI | laterais e base |
| fundo-08-drone-radar | Drone em repouso, radar, circuito | UAS, C-UAS, tecnologia, COANT | sup. esq. (radar), inf. dir. (drone) |
| fundo-09-eua-capitolio | Bandeira dos EUA, globo das Américas, Capitólio | EUA, política americana, Brasil–EUA | sup. esq. (bandeira), base |
| fundo-10-rio-mapa-relevo-bussola | Mapa em relevo do Rio com rota, bússola | Planejamento operacional, rotas, proteção executiva no Rio | sup. dir. (bússola), base |
| fundo-11-rio-entardecer-kimono | Rio ao entardecer, gola de kimono | Jiu-jitsu + Rio, disciplina, mentalidade | base, arco no sup. dir. |
| fundo-12-kimono-faixa-geometrico | Kimono preto, faixa marrom, planos metálicos | Jiu-jitsu, método, infoproduto | inf. esq., lateral direita |
| fundo-13-drone-topo-rio | Drone visto de cima, Rio na base | Operações com drone no Rio, COANT | sup. esq. (drone), base |
| fundo-14-faixa-marrom-kimono | Nó da faixa marrom sobre kimono | Jiu-jitsu, graduação, treino | base |
| fundo-15-kimono-rio-mapa-drone | Kimono, mapa do Rio com rota, drone | Perfil pessoal: BJJ + Rio + drone | sup. esq., base |
| fundo-16-kimono-rio-drone-hud | Kimono e faixa, Rio, drone em HUD | Perfil pessoal, apresentação, bio | sup. dir. (drone), inf. esq. |

## Posição do logo

- Padrão: canto superior esquerdo.
- Placas 08, 09, 13 e 15: o canto superior esquerdo tem elemento visual. Nelas o logo vai no canto
  superior direito (`top:26px; right:30px`), sem scrim. No `roteiro.json`: `"logo": "dir"`.
  Esta posição foi proposta e ainda aguarda a aprovação do João.
- Num carrossel que use uma dessas quatro placas, o logo muda de lado só nos slides que as usam.

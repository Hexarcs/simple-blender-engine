# PAY OR DIE — Mapa de sincronização

**Versão:** 1 — 2026-12-02
**Base:** áudio ElevenLabs já gerado (`src/videos/pay-or-die/meta.json`) + marcadores e keyframes dos quatro `.blend`.

> **Regra deste mapa:** o áudio é mestre. Os frames de vídeo abaixo são **alvos de reedição**; a cena será re-timada para caber neles. Ajustes finos de ±12 frames são esperados depois da primeira escuta/render.

---

## 1. Premissas

- **24 fps** em todo o filme.
- A fala soma **213,42 s**. Com `paddingFrames: 6` (0,25 s) por cena, a grade de
  tempo totaliza **220,25 s** (5.286 frames).
- Acrescentamos **80 frames (3,33 s) de intro** antes da primeira fala: o carro da Receita chega e para.
- **Duração final de vídeo: 5.366 frames = 223,58 s (3 min 43,6 s).**
- Cada cena de áudio começa em um frame fixo. O vídeo se adapta a ela, não o contrário.

### Fórmula de posicionamento

- Início da cena (frame 1-indexado) = `startFrame do meta + 81`.
- Fim inclusivo = `início + durationInFrames − 1`.
- Exemplo: `d01_notificado` tem `startFrame 0` e `77` frames → começa no frame **81** e termina no **157**.

---

## 2. Grade global do áudio

| # | Cena | Voz | Conteúdo | Início | Fim | Frames | Seg. |
|---|---|---|---|---|---|---|---|
| 1 | `d01_notificado` | BUROCRATA | “Boa tarde. O senhor está sendo notificado.” | 81 | 157 | 77 | 2,95 |
| 2 | `d02_paguei` | COMERCIANTE | “Notificado do quê? Eu paguei tudo.” | 158 | 216 | 59 | 2,17 |
| 3 | `d03_taxas` | BUROCRATA | Lista das taxas | 217 | 514 | 298 | 12,15 |
| 4 | `d04_taxa_da_taxa` | COMERCIANTE | “Taxa da taxa?” | 515 | 548 | 34 | 1,15 |
| 5 | `d05_assine` | BUROCRATA | “É para custear… Assine.” | 549 | 664 | 116 | 4,54 |
| 6 | `d06_assalto` | COMERCIANTE | “Isso é assalto com carimbo.” | 665 | 743 | 79 | 3,00 |
| 7 | `d07_e_a_lei` | BUROCRATA | “É a lei.” | 744 | 770 | 27 | 0,86 |
| 8 | `d08_lei_assalto` | COMERCIANTE | “Então a lei é assalto.” | 771 | 811 | 41 | 1,44 |
| 9 | `d09_ouvidos` | BUROCRATA | “O Estado tem ouvidos grandes.” | 812 | 904 | 93 | 3,60 |
| 10 | `d10_porta` | COMERCIANTE | “E eu tenho uma porta. Pode ir.” | 905 | 953 | 49 | 1,75 |
| 11 | `d11_recusando` | BUROCRATA | “O senhor está recusando?” | 954 | 1002 | 49 | 1,75 |
| 12 | `d12_estou` | COMERCIANTE | “Estou.” | 1003 | 1029 | 27 | 0,86 |
| 13 | `d13_outro_jeito` | BUROCRATA | “Vai pagar de outro jeito.” | 1030 | 1094 | 65 | 2,46 |
| 14 | `n01_o_nao` | NARRADOR | O carro foi embora; o “não” ecoa | 1095 | 1377 | 283 | 11,52 |
| 15 | `n02_escala` | NARRADOR | O Estado escala; o cerco policial | 1378 | 1741 | 364 | 14,89 |
| 16 | `n03_canhao` | NARRADOR | O segredo no telhado: o canhão | 1742 | 1960 | 219 | 8,86 |
| 17 | `n04_agua` | NARRADOR | A água azul; o policial enxerga | 1961 | 2325 | 365 | 14,94 |
| 18 | `n05_policiais` | NARRADOR | Os oito vão embora; o dono comemora | 2326 | 2776 | 451 | 18,52 |
| 19 | `n06_escada` | NARRADOR | O Estado tem escada; os tanques | 2777 | 3091 | 315 | 12,85 |
| 20 | `n07_tanques` | NARRADOR | Os seis tanques repelidos | 3092 | 3360 | 269 | 10,95 |
| 21 | `n08_limite` | NARRADOR | A resistência funciona… não existe limite | 3361 | 3703 | 343 | 14,03 |
| 22 | `n09_aviao` | NARRADOR | O avião; a água não alcança o céu | 3704 | 4212 | 509 | 20,92 |
| 23 | `n10_caveira` | NARRADOR | A bomba, a caveira, o dono caído | 4213 | 4718 | 506 | 20,79 |
| 24 | `n11_conta` | NARRADOR | Pague ou morra | 4719 | 5232 | 514 | 21,13 |
| 25 | `n12_bitcoin` | NARRADOR | Bitcoin resolve isso! | 5233 | 5366 | 134 | 5,33 |

---

## 3. Divisão por capítulos

| Cap. | Cenas de áudio | Frames locais | Frames globais | Duração | Frames atuais | Fator |
|---|---|---|---|---|---|---|
| 1 | `d01`–`n01` | 1–1377 | 1–1377 | 57,38 s | 400 | 3,44× |
| 2 | `n02`–`n05` | 1–1399 | 1378–2776 | 58,29 s | 330 | 4,24× |
| 3 | `n06`–`n08` | 1–927 | 2777–3703 | 38,62 s | 400 | 2,32× |
| 4 | `n09`–`n12` | 1–1663 | 3704–5366 | 69,29 s | 340 | 4,89× |
| **Total** |  |  | **1–5366** | **223,58 s** | **1470** | **3,65×** |

Os cortes entre capítulos caem **exatamente** em início de cena de áudio:

- Cap. 2 começa no frame **1378**, primeiro frame de `n02_escala`.
- Cap. 3 começa no frame **2777**, primeiro frame de `n06_escada`.
- Cap. 4 começa no frame **3704**, primeiro frame de `n09_aviao`.

---

## 4. Cue sheet — pontos críticos

| Frame global | Cue | O que deve estar em cena |
|---|---|---|
| 1–80 | Intro | Carro da Receita chega e para. Nenhuma fala. |
| 81 | Primeira fala | Burocrata já diante do comerciante. |
| 217 | “taxa de funcionamento…” | O papel com selo vermelho em quadro. |
| 515 | “Taxa da taxa?” | Close do comerciante, incrédulo. |
| 665 | “assalto com carimbo” | O comerciante empurra o papel com a mão. |
| 1095 | Narração entra | Carro começa a ir embora; comerciante sozinho. |
| 1378 | Novo capítulo | Cerco policial: viaturas e oito policiais. |
| 1742 | “segredo no telhado” | Insert do canhão de barril azul. |
| 1961 | “água azul” | Primeiro jato atinge os policiais. |
| 2326 | “Um por um…” | Policiais viram as costas; carros começam a sair. |
| 2647 | “O comerciante ergueu os braços” | Corte para o dono comemorando. |
| 2777 | Novo capítulo | Entardecer; tanques surgindo. |
| 3092 | “Jato azul, um por um” | Montagem dos seis tanques sendo repelidos. |
| 3361 | “Não existe.” | Plano aéreo final, mercado isolado. |
| 3704 | Novo capítulo | Avião monomotor entrando no céu. |
| 4213 | “O mercado virou fumaça” | Impacto da bomba no telhado. |
| 4634 | “ficou o dono do mercado” | Revelação do comerciante caído. |
| 4719 | “Pague ou morra” | Close do comerciante no chão. |
| 5233 | “Bitcoin resolve isso!” | Último close; segurar até o fim. |
| 5366 | Fim | Corte final, sem fade. |

---

## 5. Mapa por capítulo

### Capítulo 1 — A cobrança
**Frames 1–1377 · 57,38 s**

| Plano | Frames locais | Frames globais | Áudio | Ação / câmera |
|---|---|---|---|---|
| 1.1 | 1–80 | 1–80 | — | Plano geral da estrada. O carro da Receita chega e para diante do mercado. |
| 1.2 | 81–216 | 81–216 | `d01`, `d02` | Plano médio dois-shot na porta. Burocrata notifica; comerciante reage. |
| 1.3 | 217–514 | 217–514 | `d03` | Burocrata lê a lista. Sugestão: 217–330 insert do papel/selo; 331–514 plano médio da reação do comerciante. |
| 1.4 | 515–664 | 515–664 | `d04`, `d05` | Close do comerciante em “Taxa da taxa?”; burocrata estende o papel e diz “Assine”. |
| 1.5 | 665–811 | 665–811 | `d06`–`d08` | Contraplano: comerciante empurra o papel (“assalto com carimbo”); “É a lei”; “Então a lei é assalto”. |
| 1.6 | 812–1002 | 812–1002 | `d09`–`d11` | Burocrata inclina o corpo e ameaça; comerciante aponta para a porta; “O senhor está recusando?”. |
| 1.7 | 1003–1094 | 1003–1094 | `d12`, `d13` | Close do comerciante: “Estou.” Burocrata: “Vai pagar de outro jeito”, e vira as costas. |
| 1.8 | 1095–1377 | 1095–1377 | `n01` | Os dois voltam ao carro; o carro parte. Câmera fica no comerciante, que observa sozinho. Fechar em close. |

**Cortes internos propostos:** 1.3 em 330; 1.4 em 549; 1.5 em 744 e 771; 1.6 em 905 e 954; 1.7 em 1030; 1.8 em 1261 (push-in final).

**Diferença para o `.blend` atual:** hoje é um único plano contínuo de 400 frames. Será preciso criar 3–4 câmeras de cobertura (dois-shot, close do burocrata, close do comerciante, insert do papel) e retimar os gestos existentes. Não há lip sync: a atuação é corporal e a montagem carrega o diálogo.

---

### Capítulo 2 — A polícia
**Frames 1378–2776 · 58,29 s · locais 1–1399**

| Plano | Frames locais | Frames globais | Áudio | Ação / câmera |
|---|---|---|---|---|
| 2.1 | 1–364 | 1378–1741 | `n02` | Cerco. 1–120: policiais entram e formam a linha; 121–260: câmera sobe e revela as 4 viaturas; 261–364: push lento, tensão. Comerciante recua para dentro da loja. |
| 2.2 | 365–583 | 1742–1960 | `n03` | Insert do canhão no telhado: pallet, bomba de ferro, mangueira, barril azul. O cano gira; o jato começa a se formar no fim (≈560–583). |
| 2.3 | 584–948 | 1961–2325 | `n04` | O jato varre os oito policiais. Oito despertares de ~45 frames cada (≈584, 629, 674, 719, 764, 809, 854, 899). Alternar drone com closes dos policiais ficando azuis. |
| 2.4 | 949–1269 | 2326–2646 | `n05` (1ª parte) | Policiais viram as costas, caminham para as viaturas; carros saem em quatro ondas (≈949, 1030, 1111, 1192). Campo se esvazia. |
| 2.5 | 1270–1399 | 2647–2776 | `n05` (2ª parte) | Corte para o dono: o comerciante reaparece na porta, ergue os braços, sorri. Push-in. |

**Diferença para o `.blend` atual:** o miolo (330 frames) já tem os oito policiais, as quatro viaturas e o canhão; basta esticar os planos e redistribuir os despertares. O shot do dono passa a durar ~5,4 s.

---

### Capítulo 3 — Os tanques
**Frames 2777–3703 · 38,62 s · locais 1–927**

| Plano | Frames locais | Frames globais | Áudio | Ação / câmera |
|---|---|---|---|---|
| 3.1 | 1–315 | 2777–3091 | `n06` | 1–90: corte do entardecer, mercado iluminado; 91–200: tanques surgem um a um; 201–315: revelação aérea dos seis em anel. |
| 3.2 | 316–584 | 3092–3360 | `n07` | Montagem dos seis ataques: ≈36 frames por tanque (316, 352, 388, 424, 460, 496). Em 536–584, corte para o comerciante comemorando. |
| 3.3 | 585–927 | 3361–3703 | `n08` | Aéreo subindo: tanques azuis se afastam. 751–927: plano largo do mercado isolado; segurar. “Não existe.” cai nos últimos ~3 s. |

**Diferença para o `.blend` atual:** a estrutura de 19 marcadores já cobre os seis tanques. O trabalho é re-timar os ciclos para 269 frames e **mover a comemoração do comerciante** para o fim de `n07`; o final do capítulo passa a ser o campo vazio, não a festa.

---

### Capítulo 4 — O bombardeio
**Frames 3704–5366 · 69,29 s · locais 1–1663**

| Plano | Frames locais | Frames globais | Áudio | Ação / câmera |
|---|---|---|---|---|
| 4.1 | 1–509 | 3704–4212 | `n09` | 1–180: PROP, avião mergulha; 181–360: CANNON, o canhão mira em vão; 361–460: ORBIT, avião passa sobre o telhado; 461–509: bomba se desprende e cai. Impacto no frame 510. |
| 4.2 | 510–1015 | 4213–4718 | `n10` | 510–620: clarão, fogo, vidro estilhaçado; 621–800: fumaça e caveira crescendo; 801–930: rua destruída; 931–1015: revelação do comerciante caído. |
| 4.3 | 1016–1529 | 4719–5232 | `n11` | 1016–1150: close do comerciante; 1151–1280: insert do canhão tombado; 1281–1400: ruínas/fumaça; 1401–1529: volta ao rosto caído. “Pague ou morra” nos últimos frames. |
| 4.4 | 1530–1663 | 5233–5366 | `n12` | 1530–1600: último olhar amplo das ruínas; 1601–1663: close final; “Bitcoin resolve isso!” e segurar até o fim. |

**Diferença para o `.blend` atual:** o ataque hoje acontece em 4 s. A aproximação passará a ~19 s, o impacto será deslocado para o frame local 510, a caveira ganhará ~12 s de tela e será necessário um insert novo do canhão tombado (câmera nova na rua).

---

## 6. Resumo das alterações por `.blend`

| Cap. | `.blend` | Frame final | Trabalho principal |
|---|---|---|---|
| 1 | `burocratic_harassment.blend` | 1377 | Criar cobertura de câmeras para o diálogo; retimar gestos; estender a saída do carro. **Maior esforço.** |
| 2 | `police_coercion.blend` | 1399 | Esticar aberturas, redistribuir os 8 despertares, re-timar as 4 ondas de carros. |
| 3 | `market_tanks.blend` | 927 | Re-timar os 6 ciclos, mover a comemoração para o fim de `n07`. |
| 4 | `house_bomb_sunset.blend` | 1663 | Atrasar o bombardeio, alongar caveira, criar insert do canhão e do comerciante caído. |

---

## 7. Plano de render

- **Total a renderizar:** 5.366 frames a 24 fps, 1280×720.
- **GPU remota:** ~0,5 s/frame → **~45 min** de render, mais encode e transferência.
- **Local:** ~2,6 s/frame → **~3,9 h**. Não recomendado.
- Renderizar os quatro capítulos separadamente e concatenar com `ffmpeg`.
- Fazer **testes de 3–5 s** por trecho alterado antes do render completo.
- O áudio final será mixado sobre o vídeo montado; a imagem segue a grade deste mapa.

---

## 8. Áudio final

- Fonte: os 25 MP3 em `public/videos/pay-or-die/audio/`.
- Pausas atuais: 0,25 s entre cenas (já embutidas na grade).
- Ajustes previstos após escuta:
  - Diálogo: pausas de 0,15–0,25 s.
  - Transições de bloco: até 0,5 s.
  - Se algum ajuste mudar a duração, **deslocar os frames seguintes**, mantendo a relação áudio→imagem.
- Saída final: AAC 48 kHz no MP4 (o MP3 é 44,1 kHz; o ffmpeg reamostra).

---

## 9. Observações de direção

- **Sem lip sync:** os personagens não têm visemes. O diálogo funciona com planos/contraplanos e gestos; a câmera deve cortar nas réplicas.
- **A água não fere:** o azul é a metáfora visual do discernimento. Manter os planos de reação dos policiais/tanques legíveis.
- **O final é seco:** sem fade, sem créditos. A última frase (“Bitcoin resolve isso!”) cai sobre o comerciante caído e o filme termina.
- **Possível ajuste:** se a narração de `n11` (21 s) parecer longa demais sobre o mesmo plano, usar o insert do canhão e as ruínas como respiro, como proposto no plano 4.3.

# Handoff — Casa + Avião + Bomba (`HouseScene`)

> Documento de passagem de bastão para um novo chat/sessão que vai evoluir
> esta cena e fazer um vídeo mais detalhado.
> Criado em 2026-11-29, Blender 4.5.9 LTS, via MCP for Blender.
> **A fonte da verdade é o arquivo `house_bomb.blend`.** Não existe script de
> build no repositório para esta cena; ela foi construída e animada via `bpy`
> no Blender aberto e salva. Para mudar qualquer coisa, edite o `.blend`
> (via MCP/`execute_blender_code` ou manualmente).

---

## 0. Resumo em 10 linhas

- Cena low-poly (`HouseScene`) com casinha, 12 árvores, chão de grama, e um
  avião procedural vermelho que faz um sobrevoo, solta uma bomba e acerta o
  telhado.
- Animação de **96 frames a 24 fps** (4,0 s), câmera **fixa**, física
  **estilizada** (gravidade efetiva ~41,6 m/s²), tudo por **keyframes** —
  nenhuma simulação/física de tempo real.
- Avião cruza a casa no **frame 72**; a bomba é solta no **frame 54**
  (≈75% da aproximação); impacto no telhado exatamente no frame 72.
- Explosão em geometria keyframed (clarão, bola de fogo, fumaça, destroços,
  luz), sem volumetria.
- Render configurado em 1280×720, EEVEE Next, 32 amostras, saída
  `//renders/frame_`.
- Preview de rascunho já gerado em `house_bomb_preview.mp4`.
- A casa **não é destruída** (só recebe fogo/fumaça).
- As bibliotecas de assets estão ligadas, mas **Poly Pizza e Sketchfab exigem
  API key** e a Poly Haven não tem avião — por isso o avião é procedural.
- O arquivo contém **apenas** a `HouseScene`; a cena original `CubeOrbit`
  fica separada em `build/scene.blend` (não mexa nela por engano).
- GPU remota estava desligada; tudo foi feito/renderizado localmente.

---

## 1. Arquivos do projeto

Pasta: `projects/house_bomb/`

| Arquivo | O que é |
|---|---|
| `house_bomb.blend` | Projeto Blender (1,6 MB). Contém **apenas** a `HouseScene`; a `CubeOrbit` fica em `build/scene.blend` |
| `house_bomb_preview.mp4` | Preview 640×360, 24 fps, 96 frames, 4,0 s (rascunho) |
| `still_impact.png` | Still do frame 76 (explosão), 1280×720, 32 amostras |
| `house_scene.png` | Still antigo, só casa + árvores (antes do avião) |
| `renders/` | Destino dos frames da render final (`frame_0001.png`…) |
| `README.md` | Resumo curto do projeto |
| `readme_house_bom.md` | Este documento |
| `.gitignore` | Ignora `renders/` (o `.gitignore` raiz já ignora `*.blend`, `*.mp4`) |

O `.blend` foi salvo com o caminho de saída `//renders/frame_` (relativo à
pasta do blend), frame atual 1, e a câmera `SceneCamera` ativa.

---

## 2. Configuração da cena (estado salvo)

| Item | Valor |
|---|---|
| Cenas no arquivo | `HouseScene` (a `CubeOrbit` está em `build/scene.blend`) |
| Cena ativa | `HouseScene` |
| Frame range | 1 → 96 |
| FPS | 24 |
| Resolução | 1280 × 720, 100% |
| Engine | `BLENDER_EEVEE_NEXT` |
| Amostras TAA | 32 |
| Persistent Data | ligado (`use_persistent_data = True`) |
| Raytracing (EEVEE) | desligado |
| Saída | `//renders/frame_`, PNG RGB |
| Câmera | `SceneCamera`, `(62, 0, 19)`, lente 35 mm, clip_end 5000 |
| Alvo da câmera | `CamTarget` em `(0, 0, 9,3)`, constraint Track To |
| Mundo | `HouseWorld`, fundo `(0.42, 0.60, 0.85)`, strength 0.45 |
| Compositor | `R_LAYERS → GLARE → COMPOSITE` (FOG_GLOW, threshold 1, size 7) |
| Objetos | 105 no total |
| Luzes | `Sun` (SUN, 4.2), `Fill` (AREA, 250 W), `ExplosionLight` (POINT, keyframed) |

---

## 3. O que existe na cena

### 3.1 Casa (estática)

Medidas usadas como referência:

- Largura da casa (`HW`) = **4,2 m**; profundidade 3,4 m.
- Fundação até `z = 0.3`; paredes de 2,5 m; **cumeeira do telhado em `z = 4.3`**.
- Porta na frente, centrada em `x = 0`, `y = -1,7` (face frontal em `y = -1,7`).
- Chaminé em `(1.15, 0.55)`.
- Caminho sai da porta no sentido **-Y**.

Objetos: `House_Foundation`, `House_Walls`, `House_Roof` (duas águas),
`House_Chimney`, `House_Door`, `House_WinL`, `House_WinR`, `House_WinSide`,
`House_Step`, `Path`.

### 3.2 Terreno e árvores

- `Ground`: plano 2000 × 2000 m em `z = -0.01` (grande para a borda não
  aparecer no horizonte).
- 12 árvores (`Tree_00` … `Tree_11`). Pares: as de índice par são frondosas
  (`*_Crown`, `*_Crown2`, `*_Crown3`, `*_Trunk`); as ímpares são pinheiros
  (`*_A`, `*_B`, `*_C`, `*_Trunk`).
- Arbustos: `Bush_0` … `Bush_3`.
- **Maior árvore medida: 5,16 m** (pinheiro), usada como referência de altura.

### 3.3 Avião (procedural)

- Raiz: empty **`Airplane`**; todas as peças são filhas dela.
- Referencial local: nariz em **+Y**, fundo do trem de pouso em `z = 0`,
  envergadura **11 m**, comprimento **9,2 m**.
- Peças: `Plane_Fuselage`, `Plane_Wing` (asa baixa trapezoidal),
  `Plane_TailPlane`, `Plane_Fin`, `Plane_Spinner`, `Plane_Hub`,
  `Plane_Blade_0/1/2` (hélice 3 pás, animada), `Plane_Window_L/R`,
  `Plane_Canopy` (vidro), `Plane_Wheel_-1/1`, `Plane_Strut_-1/1`,
  `Plane_NoseWheel`, `Plane_NoseStrut`.
- Materiais: `PlaneBody` (vermelho), `PlaneWing` (creme), `PlaneDark`,
  `PlaneTire`, `PlaneMetal`, `Glass` (compartilhado com as janelas da casa).
- Altitude do fundo do avião: **15,49 m** = 3× a maior árvore (5,16 m).
- Hélice: rotação de **25°/frame** (≈6,6 voltas em 4 s), keyframes lineares em
  `rotation_euler.y` de cada pá.

> Nota histórica: quando o avião foi posicionado parado, ele ficou a **42 m da
> porta** (10 × 4,2 m) em `y = -43,7`, com o fundo a 15,49 m. Depois, para a
> animação de sobrevoo, a posição inicial passou a ser `y = -39,6` (frame 1).
> Se quiser recolocar a regra dos “10 larguras” no frame 1, ajuste `Y0` e
> recalcule a bomba (ver seção 6).

### 3.4 Bomba

- Raiz: empty **`Bomb`**; filhas: `Bomb_Body` (cilindro), `Bomb_Nose` (cone),
  `Bomb_Fin_0/1/2`.
- Referencial local: nariz em +Y; o empty é rotacionado **-75° em X** para
  apontar para baixo/à frente.
- Comprimento ~1,2 m, diâmetro ~0,32 m.
- Escala do empty vai a **0 no frame 72** (é assim que ela “desaparece” no
  impacto; `hide_render` não propaga para filhos).

### 3.5 Explosão

- Raiz: empty **`ExplosionFX`** em **`(0, 0, 4.4)`** (logo acima da cumeeira).
- `Fx_Flash`: esfera emissiva branca (raio 1,0), clarão curto.
- `Fx_Fire`: esfera emissiva laranja (raio 1,2), bola de fogo.
- `Fx_Smoke_0/1/2`: esferas cinza com **alpha animado** (material
  `FxSmoke` com `surface_render_method = 'BLENDED'`).
- `Fx_Debris_0…5`: 6 cubos pequenos com arcos manuais (sem colisão).
- `ExplosionLight`: POINT laranja em `(0, 0, 5.2)`, `energy` keyframed no
  datablock da luz (o objeto não tem action própria).

---

## 4. Roteiro e números exatos

Velocidade do avião: **V = 0,5577 m/frame** (≈13,4 m/s), interpolação LINEAR.

```
y(f) = -39.6 + V * (f - 1)        # posição Y do avião no frame f
```

| Frame | Evento |
|---|---|
| 1 | avião em `(0, -39.6, 15.49)` — entra em cena por volta do frame 15 |
| 54 | **solta a bomba**: avião em `y = -10.04` (≈74,6% da aproximação) |
| 54 → 72 | bomba cai (18 frames): avança 10,04 m e desce 11,69 m |
| 72 | **impacto** em `(0, 0, 4.30)`, na cumeeira; o avião cruza a casa exatamente aqui |
| 72 → 75 | clarão branco (`Fx_Flash`) + luz laranja de 3200 W |
| 72 → 90 | bola de fogo (`Fx_Fire`), expande e esvaece |
| 74 → 96 | fumaça sobe e desvanece |
| 72 → 94 | destroços voam e desaparecem |
| 96 | avião em `y = 13.38` (ainda dentro do quadro) |

### Parábola da bomba (baked, frame a frame)

Gravidade efetiva **g_eff = 41,6 m/s²** (≈4,2× a real), de propósito:

```
t  = (f - 54) / 24
y  = -10.04 + V * (f - 54)
z  = 15.99 - 0.5 * g_eff * t²
```

No frame 72: `y = 0.00`, `z = 4.30` (cumeeira). A bomba é visível até o
frame 71 e tem escala 0 no 72.

### Keyframes principais (para inspecionar no Blender)

- `Airplane`: `location` em 1 e 96 (LINEAR).
- `Bomb`: `location` em 1, 54 e 55…72 (20 chaves); `scale` 1→0 em 71/72.
- `Fx_Flash`: `scale` 0 até 71; 0,8 (72), 3,0 (73), 2,2 (74), 0,6 (75), 0 (76).
  Emissão: 25 (72) → 15 (73) → 4 (74) → 0 (75).
- `Fx_Fire`: `scale` 0,4 (72) → 1,3 (74) → 2,1 (80) → 2,6 (88) → 0 (92).
  Emissão: 6 (72) → 3,5 (78) → 1,2 (86) → 0 (90).
- `Fx_Smoke_*`: `scale` 0 até 73 → 0,5 (74) → 1,6 (82) → 2,2 (90) → 2,4 (96);
  `location.z` sobe de 0,6/1,4/2,1 até +3,2; `Alpha` 0 → 0,55 (76) → 0,45 (88)
  → 0 (96).
- `ExplosionLight.energy`: 0 (71) → 3200 (72) → 1600 (76) → 0 (84).
- `Fx_Debris_*`: escala 0 (71) → 1 (72) → 0 (94); posição 79 → 90.

### Câmera

Fixa em `(62, 0, 19)`, lente 35 mm, apontando para `(0, 0, 9,3)` via `Track To`
(`CamTarget`). Vista lateral: o avião entra pela esquerda, a casa fica no
centro e a explosão acontece no centro, com o avião passando por cima.
Sem shake, sem cortes.

---

## 5. Técnicas usadas (e por quê)

- **Tudo keyframe, nada de simulação.** Bomba, explosão e destroços são
  determinísticos: o render remoto/local pode renderizar frames fora de ordem
  sem depender de estado.
- **Interpolação LINEAR** nas curvas de movimento, para velocidade constante.
- **Parábola calculada e “baked”** (uma chave por frame) — exata e barata.
- **Visibilidade por escala 0** (não por `hide_render`): `hide_render` no pai
  **não** afeta os filhos; a bomba é um empty com filhos, então escala 0 no
  empty é o jeito certo.
- **Emissão via Principled BSDF** (`Emission Color` + `Emission Strength`)
  keyframed nas entradas do nó. Sob AgX, emissão muito alta estoura para
  branco — por isso os valores foram baixados (o fogo laranja ficaria branco
  com strength 25).
- **Fumaça translúcida** com `mat.surface_render_method = 'BLENDED'` e `Alpha`
  keyframed.
- **Glare no compositor** (EEVEE Next não tem bloom nativo).
- **Persistent Data** ligado e sem raytracing: render mais rápido em animação.
- **Chão de 2000 m + clip_end 5000**: o clip_end padrão de 100 m cortava o
  chão e criava uma linha falsa no horizonte.

### Pegadinhas já encontradas (importante para o próximo chat)

1. **`matrix_world` desatualizado** logo após criar/parentear objetos: chame
   `bpy.context.view_layer.update()` antes de medir bounding boxes.
2. **Blender 4.4+ mudou as Actions (slotted actions).** Para pegar as F-curves
   de um objeto/material, use um fallback:
   `action.fcurves` → senão `action.layers[*].strips[*].channelbag(slot).fcurves`.
   (Foi usado o helper `fcurves_of()` na sessão.)
3. **`hide_render` não propaga para filhos.** Use escala 0 no pai ou keyframe
   de `hide_render` em cada mesh.
4. **AgX dessatura emissão forte** → branco. Ajuste `Emission Strength`.
5. **EEVEE Next não tem Bloom** → nó Glare no compositor.
6. **Bibliotecas de assets**: os flags ficam por cena em
   `scene.blendermcp_use_polyhaven` / `..._sketchfab` / `..._polypizza`.
   Estão ligados, mas Poly Pizza e Sketchfab pedem API key
   (painel MCP, tecla `N` na viewport) — sem key, `search_assets` falha.
7. **O arquivo tem duas cenas.** Garanta `HouseScene` ativa antes de editar.
8. **A tela pode estar em qualquer frame** (playback); o `.blend` foi salvo no
   frame 1.

---

## 6. Como reeditar / mudar o roteiro

Sempre edite a cena `HouseScene` no `.blend` via `bpy` (MCP) ou manualmente.
As peças estão agrupadas em empties: `Airplane`, `Bomb`, `ExplosionFX`.

### Mudar velocidade / trajeto do avião

- `Airplane.location` tem 2 chaves (frames 1 e 96). Se mudar a posição inicial
  (`Y0`), a posição no frame 72 muda. Para manter o cruzamento no frame 72:
  `V = (y72 - Y0) / 71`.
- **O ponto de soltura e a parábola precisam ser recalculados** se mudar `V`,
  a altitude ou o frame de soltura. Condições:
  - impacto em `y = 0` (casa) no frame 72;
  - soltura no frame 54 com a mesma velocidade horizontal;
  - queda de `z_solto` até `z_impacto = 4.3` em 18 frames.
  `y_solto = -V * 18`; `g_eff = 2 * (z_solto - 4.3) / (18/24)²`.
  Se a soltura for no frame `fs` e o impacto em `fi`: `y_solto = -V*(fi-fs)` e
  `g_eff = 2*(z_solto - 4.3) / ((fi-fs)/24)²`.
- Se quiser a regra original “avião a 10 larguras da porta” no frame 1, use
  `Y0 = -43.7` e recalcule tudo (o impacto no frame 72 exigiria mudar V/soltura).

### Mudar a câmera

- Não há keyframes na câmera (fixa). `SceneCamera.location` + `CamTarget` +
  `camera.data.lens` mudam o enquadramento na hora.
- Para cortes, use **timeline markers** com `marker.camera` apontando para
  outra câmera: o Blender troca de câmera por frame no mesmo render.

### Melhorar a explosão

- Adicionar mais esferas de fogo/fumaça, faíscas, onda de choque, brasas,
  fumaça volumétrica (Mantaflow — mais caro), ou um asset de explosão em
  billboard com alpha.
- Adicionar Glare/compostagem extra (ex.: `Scene` → `Glare` maior).
- Adicionar **camera shake** keyframed na câmera (frames 72–80).

### Destruir/trocar a casa

- Opções: esconder a casa intacta e revelar uma versão “danificada”; usar
  boolean com um objeto animado; ou destroços com Rigid Body **baked**.
- Se usar física, **bake para keyframes** antes do render remoto (o remoto só
  tem o `.blend` e roda headless).

---

## 7. Render

### Local

```bash
blender -b projects/house_bomb/house_bomb.blend -a
```

Frames vão para `projects/house_bomb/renders/frame_####.png` (configurado
como `//renders/frame_` no blend). Depois:

```bash
ffmpeg -framerate 24 -i projects/house_bomb/renders/frame_%04d.png \
    -c:v libx264 -pix_fmt yuv420p -crf 18 \
    projects/house_bomb/house_bomb_final.mp4
```

O preview atual foi gerado a 50% (640×360) e **16 amostras**; o blend está a
100% e 32 amostras.

### Remoto (quando a GPU voltar)

- O nó remoto está descrito em `credenciais.txt` / `REMOTE_RENDER.md` (raiz do
  repo). **Ele não tem o repo**, só `scene.blend`, `render.sh`,
  `tools/video_blender.py` e frames.
- O `render.sh` remoto está fixo em **24 fps / 96 frames** — combina com esta
  animação. Envie o `.blend` (mesmo caminho/estrutura) e rode o script.
- Se mudar a duração, **ajuste antes** as constantes do `render.sh` remoto.

---

## 8. O que NÃO foi feito / limitações

- A casa **não é destruída** e a bomba não abre buraco; só há fogo, fumaça e
  destroços genéricos.
- A bomba **não é filha do avião** de verdade: a posição dela é keyframed para
  coincidir com o avião nos frames 1–54 (não há constraint/Child Of).
- Não há **colisão**; os destroços atravessam o telhado e caem por arcos manuais.
- Física **estilizada** (g_eff ≈ 41,6) — com gravidade real (9,81) a bomba
  cairia ~36 m à frente, porque a queda levaria 1,78 s.
- Sem **áudio**, sem câmera lenta, sem motion blur, sem DOF.
- Preview em baixa qualidade (rascunho).
- Avião procedural (não é asset de biblioteca).
- Nada foi renderizado no nó remoto (GPU desligada).

---

## 9. Ideias para o vídeo mais detalhado (próximos passos sugeridos)

1. **Roteiro maior** (5–8 s): mais tempo de aproximação, queda e explosão;
   ajustar `frame_end` e o `render.sh` remoto.
2. **Múltiplos planos**: plano geral (atual), close no avião soltando, contra-
   plano da casa no impacto; usar markers/câmeras.
3. **Destruição**: telhado estourando, tábuas com Rigid Body baked, buraco com
   boolean, brasas.
4. **Explosão mais rica**: mais camadas de fogo, fumaça volumétrica (se o custo
   de render compensar), faíscas, onda de choque, clarões.
5. **Câmera**: shake no impacto, leve push-in, DOF.
6. **Qualidade**: 1080p, 48–60 fps, mais amostras; render no remoto.
7. **Áudio**: faixa de som adicionada no ffmpeg (`-i audio.wav -c:a aac`).
8. **Modelo real**: se houver API key do Sketchfab/Poly Pizza, trocar o avião
   procedural por um modelo pronto mantendo a mesma hierarquia `Airplane`.

---

## 10. Histórico da sessão (o que foi feito, em ordem)

1. Criada a cena `HouseScene` (casinha, 12 árvores, arbustos, chão, sol, céu,
   câmera) — separada da `CubeOrbit`.
2. Tentativa de usar as bibliotecas de assets: ligadas via
   `scene.blendermcp_use_*`, mas Poly Pizza/Sketchfab sem API key e Poly Haven
   sem avião.
3. Avião low-poly procedural criado (fuselagem, asas, cauda, hélice, trem,
   canopy), posicionado a 15,49 m (3× maior árvore) e a 42 m da porta
   (10× largura da casa) em `y = -43,7`.
4. Composição da câmera 3/4, still renderizado e aberto no visualizador.
5. Planejado e aprovado o roteiro: 96 frames, física estilizada, câmera fixa,
   preview em vídeo.
6. Construída a animação: avião linear, bomba com soltura no frame 54 e
   parábola baked, explosão em camadas, luz, fumaça, destroços, glare.
7. Preview 640×360 renderizado e codificado em MP4; still do impacto.
8. Projeto salvo em `projects/house_bomb/`, arquivos movidos, READMEs criados.
9. Cenas separadas: o `.blend` do projeto ficou só com `HouseScene`; a
   `CubeOrbit` permanece em `build/scene.blend` (validado em Blender headless).

---

## 11. Checklist rápido para o novo chat

1. Abrir `projects/house_bomb/house_bomb.blend`.
2. Confirmar que a cena ativa é `HouseScene` e o frame 1.
3. Apertar **Espaço** na viewport (vista de câmera) para revisar o movimento
   sem render.
4. Definir as mudanças desejadas (roteiro, destruição, câmera, duração).
5. Editar via `bpy`/MCP; recalcular a bomba se mexer em velocidade/altura/frames.
6. Gerar preview rápido (50%/16 amostras) e aprovar.
7. Render final local, ou no remoto quando a GPU voltar.

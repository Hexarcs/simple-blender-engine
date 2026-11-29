# Casa + Avião e Bomba (`HouseScene`)

Projeto independente do pipeline do Cube Orbit. Cena low-poly com casinha,
árvores e um avião que faz um sobrevoo, solta uma bomba e acerta o telhado.

Documento detalhado de handoff (histórico, técnicas, pegadinhas e próximos
passos): [`readme_house_bom.md`](readme_house_bom.md).

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `house_bomb.blend` | Projeto Blender (1,6 MB) só com a cena `HouseScene`; a `CubeOrbit` fica em `build/scene.blend` |
| `house_bomb_preview.mp4` | Vídeo de preview: 640×360, 24 fps, 96 frames (4,0 s) |
| `still_impact.png` | Still do impacto/explosão (frame 76), 1280×720 |
| `house_scene.png` | Still antigo da casa antes do avião |
| `renders/` | Destino dos frames da render final (`frame_0001.png` etc.) |

## Animação

- **96 frames a 24 fps** (4,0 s), EEVEE Next, 1280×720, 32 amostras,
  Persistent Data ligado.
- Avião: voo linear a ~13,4 m/s, de `y = -39,6` (frame 1) a `y = +13,4`
  (frame 96); cruza a casa no frame 72. Hélice girando por keyframes.
- **Soltura da bomba: frame 54** (75% da aproximação), em `y = -10,04`.
- Queda: parábola calculada frame a frame (sem simulação), 11,7 m em 18
  frames. Gravidade efetiva ≈ 41,6 m/s² (estilizada, ~4,2× a real) para que
  o impacto aconteça **exatamente no frame 72**, sobre o telhado.
- Explosão: clarão (72–75), bola de fogo (72–90), fumaça (74–96), 6 destroços
  e luz laranja (72–84). Tudo keyframed, sem físicas.
- Câmera fixa: `(62, 0, 19)`, lente 35 mm, alvo `(0, 0, 9,3)`.
- Compositor: nó Glare (Fog Glow) para o clarão.

## Como renderizar

Abrir `house_bomb.blend`, deixar a cena `HouseScene` ativa e usar
`Render > Render Animation` — os frames vão para `renders/`.

Pela linha de comando:

```bash
blender -b projects/house_bomb/house_bomb.blend -a
```

Depois, para montar o MP4:

```bash
ffmpeg -framerate 24 -i projects/house_bomb/renders/frame_%04d.png \
    -c:v libx264 -pix_fmt yuv420p -crf 18 \
    projects/house_bomb/house_bomb_final.mp4
```

## Observações

- O preview é um rascunho (50% da resolução, 16 amostras); o arquivo `.blend`
  está configurado para a render final em 720p/32 amostras.
- A física é estilizada de propósito; com gravidade real a bomba cairia ~36 m
  à frente do ponto de soltura.
- A casa não é destruída — só recebe explosão, fogo e fumaça.

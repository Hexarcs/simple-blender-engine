# Cena de bar — quatro personagens, pizza e câmera

Teste de integração do pipeline nas duas máquinas.

## Cena

- Interior de casa com paredes, piso, teto, janela, estantes e quadros.
- Mesa de bar central com pizza (massa, molho, queijo, borda, pepperoni e manjericão).
- **4 personagens KayKit diferentes** ao redor da mesa: Knight, Mage, Barbarian e Rogue.
- Iluminação interna com luminária pendente e preenchimentos.
- Câmera:
  - frames **1–60**: flutua da esquerda para a direita a uma distância fixa;
  - frames **61–84**: transição suave para perto da pizza;
  - frames **85–144**: uma órbita completa de 360° ao redor da pizza.
- 1280×720, 24 fps, 144 frames (6 s), Eevee com 32 amostras.

## Resultado

| | Local | Remoto |
|---|---:|---:|
| CPU | AMD Ryzen 3 3200G, 4C/4T | AMD Ryzen 5 1600X, 6C/12T |
| GPU | Radeon Vega integrada | Radeon RX 580 2048SP |
| Blender | 4.5.9 LTS | 4.5.9 LTS |
| Render dos 144 frames | **585,572 s** (9 min 45,6 s) | **107,043 s** (1 min 47,0 s) |
| Média por frame | **4,0665 s** | **0,7434 s** |
| Codificação MP4 | 5,028 s | 2,235 s |
| Total render + encode | **590,600 s** | **109,277 s** |
| Vídeo | 2.358.803 bytes | 2.421.288 bytes |

O nó remoto foi **~5,47× mais rápido no render** e **~5,40× no total**.
Ambos os renders terminaram com `blender_exit=0`, 144/144 frames e MP4
H.264 High em yuv420p.

## Arquivos

```text
benchmarks/bar_pizza/
├── scene_bar_pizza.py
├── run_local.py
├── run_remote.sh
└── output/
    ├── bar_pizza_remote.mp4
    ├── local_contact.png
    ├── remote_contact.png
    ├── benchmark_remote.json
    └── local/
        ├── bar_pizza_local.mp4
        ├── benchmark_local.json
        └── frames/
```

Vídeos:

```bash
xdg-open benchmarks/bar_pizza/output/local/bar_pizza_local.mp4
xdg-open benchmarks/bar_pizza/output/bar_pizza_remote.mp4
```

O original remoto fica em `$REMOTE_BAR_DIR/bar_pizza_remote.mp4`.

## Reproduzir

Os dados de conexão estão em `credenciais.txt`, que não é versionado:

```bash
source ./credenciais.txt
```

Gerar a cena local:

```bash
./.blender/runtime/blender -b --factory-startup \
  --python benchmarks/bar_pizza/scene_bar_pizza.py
```

Render local:

```bash
python3 benchmarks/bar_pizza/run_local.py
```

Render remoto:

```bash
scp benchmarks/bar_pizza/scene_bar_pizza.blend \
    "$SSH_ALIAS:$REMOTE_BAR_DIR/scene_bar_pizza.blend"
scp benchmarks/bar_pizza/run_remote.sh \
    "$SSH_ALIAS:$REMOTE_BAR_DIR/run_remote.sh"
ssh "$SSH_ALIAS" \
    "chmod +x $REMOTE_BAR_DIR/run_remote.sh; $REMOTE_BAR_DIR/run_remote.sh"
scp "$SSH_ALIAS:$REMOTE_BAR_DIR/bar_pizza_remote.mp4" \
    benchmarks/bar_pizza/output/bar_pizza_remote.mp4
```

A instalação e o contexto completo do nó GPU estão em
[`../../REMOTE_RENDER.md`](../../REMOTE_RENDER.md).

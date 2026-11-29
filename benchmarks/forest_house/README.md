# Benchmark — floresta, casa e drone

Cena procedural criada para comparar o render local com o render no nó GPU
remoto. Os dados de conexão ficam em `credenciais.txt`, fora do Git.

## Cena

- Casa central estilizada, com telhado de duas águas, porta, janelas e chaminé.
- **8 árvores** (pinheiros e árvores redondas), arbustos e pedras.
- **4 bonequinhos KayKit** ao redor da casa: Knight, Mage, Barbarian e Rogue.
- Câmera de drone em órbita de 360° a 8,5 m de altura.
- 120 frames a 24 fps (5 s), 1280×720, Eevee com 32 amostras.
- Personagens em animação Idle, com o ciclo ajustado para o loop da cena.

O arquivo `scene_forest.blend` é autocontido e contém as texturas empacotadas.

## Resultado medido

| | Local | Remoto |
|---|---:|---:|
| CPU | AMD Ryzen 3 3200G, 4C/4T | AMD Ryzen 5 1600X, 6C/12T |
| GPU | Radeon Vega integrada | Radeon RX 580 2048SP |
| Blender | 4.5.9 LTS | 4.5.9 LTS |
| Render dos 120 frames | **312,738 s** (5 min 12,7 s) | **65,197 s** (1 min 5,2 s) |
| Média por frame | **2,6062 s** | **0,5433 s** |
| Codificação MP4 | 3,147 s | 1,673 s |
| Total render + encode | **315,885 s** | **66,870 s** |
| Vídeo | 1.516.867 bytes | 1.546.496 bytes |

**A máquina remota foi ~4,80× mais rápida no render** e ~4,72× no total,
incluindo a codificação. A diferença é explicada pela combinação de CPU e GPU:
a máquina local usa a Radeon Vega integrada do Ryzen 3 3200G; a remota tem uma
Radeon RX 580 dedicada e um Ryzen 5 1600X.

Ambos os vídeos ficaram em H.264 High, yuv420p, 1280×720, 24 fps, 120 frames e
5,00 s.

## Metodologia

- Mesmo `.blend` gerado localmente e copiado para a remota.
- Mesmo Blender 4.5.9 LTS, Eevee, 32 amostras, 120 frames, 1280×720.
- O tempo de render vai do início do processo Blender até o término do render
  dos PNGs. Inclui inicialização e compilação/uso de shaders; uma execução de
  calibração anterior aqueceu os shaders nas duas máquinas.
- Geração da cena, cópia do `.blend` e codificação MP4 **não** estão incluídas no
  tempo de render.
- Foi uma execução única por máquina, não uma média de várias execuções.
- O remote renderizou via SSH, headless, sem `DISPLAY`.

## Arquivos gerados

```text
benchmarks/forest_house/
├── scene_forest.blend
├── scene_forest.py
├── run_local.py
├── run_remote.sh
└── output/
    ├── forest_remote.mp4          # MP4 do render remoto, copiado para cá
    ├── remote_contact.png
    ├── local_contact.png
    ├── benchmark_remote.json
    └── local/
        ├── forest_local.mp4
        ├── benchmark_local.json
        └── frames/                # PNGs do render local
```

No nó remoto:

```text
/renderizacoes/cubo_cavaleiro/benchmark_floresta/
├── scene_forest.blend
├── run_remote.sh
├── forest_remote.mp4
├── benchmark_remote.json
├── render.log
└── frames/
```

## Reproduzir

Gerar a cena local:

```bash
./.blender/runtime/blender -b --factory-startup \
  --python benchmarks/forest_house/scene_forest.py
```

Render local:

```bash
python3 benchmarks/forest_house/run_local.py
```

Render remoto:

```bash
source ./credenciais.txt
scp benchmarks/forest_house/scene_forest.blend \
    "$SSH_ALIAS:$REMOTE_BENCH_DIR/scene_forest.blend"
scp benchmarks/forest_house/run_remote.sh \
    "$SSH_ALIAS:$REMOTE_BENCH_DIR/run_remote.sh"
ssh "$SSH_ALIAS" "chmod +x $REMOTE_BENCH_DIR/run_remote.sh; $REMOTE_BENCH_DIR/run_remote.sh"
scp "$SSH_ALIAS:$REMOTE_BENCH_DIR/forest_remote.mp4" \
    benchmarks/forest_house/output/forest_remote.mp4
```

O nó remoto tem Blender global em `/usr/local/bin/blender` e não precisa de
`sudo` para renderizar. Os dados de conexão estão em `credenciais.txt`, que não
é versionado. Mais contexto do acesso e da instalação está em
[`../../REMOTE_RENDER.md`](../../REMOTE_RENDER.md).

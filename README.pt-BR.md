# Cube Orbit — mini-engine Blender auto-contida

**Português** | [English](README.md)

Renderiza um cubo central com chanfros suaves, um pequeno cavaleiro CC0
animado sobre ele, iluminação PBR de três pontos (Key, Fill, Rim) e uma câmera
em órbita completa de 360° com loop perfeito.

O **pipeline local** é autocontido nesta pasta (Blender, personagens, cena,
frames e vídeo). Também existe um **nó de render remoto** na Tailscale, com GPU
AMD e Blender global. Veja [`REMOTE_RENDER.md`](REMOTE_RENDER.md) para o estado,
os caminhos e os comandos do fluxo remoto.

Os dados de conexão do nó remoto (alias SSH, host, IP, usuário, chave e
caminhos) ficam em `credenciais.txt`, que **não é versionado**. O template
versionado é `credenciais.example.txt`; para configurar:

```bash
cp credenciais.example.txt credenciais.txt
chmod 600 credenciais.txt
```

Antes de usar os comandos abaixo, carregue o arquivo preenchido no shell:

```bash
source ./credenciais.txt
```

## Início rápido

> **Muito mais simples com um agente de código:** Se abrir este projeto no
> Claude Code, Codex ou Antigravity, a instalação fica muito mais simples. O
> agente pode executar instalação, render e validação no terminal. Você apenas
> revisa/aprova os comandos e digita a senha do `sudo` quando necessário.

```bash
./run.sh install   # baixa o Blender 4.5.9 LTS para ./.blender/
./run.sh render    # renderiza os frames e gera ./output/cube_orbit.mp4
./run.sh gui       # gera ./build/scene.blend e abre o Blender gráfico
./run.sh clean     # apaga ./output/ e ./build/ (mantém ./.blender/)
./run.sh clean --all  # apaga também ./.blender/
```

O vídeo final local fica em **`./output/cube_orbit.mp4`**. Há também uma cópia
do último render remoto em `./output/cube_orbit_remote.mp4`.

## Render local ou remoto

```bash
# local (autocontido)
./run.sh render

# remoto: gera a cena local, copia e renderiza na GPU remota
source ./credenciais.txt
./run.sh gui --build-only
scp build/scene.blend "$SSH_ALIAS:$REMOTE_RENDER_DIR/scene.blend"
ssh "$SSH_ALIAS" "$REMOTE_RENDER_DIR/render.sh"
scp "$SSH_ALIAS:$REMOTE_RENDER_DIR/cube_orbit.mp4" \
    output/cube_orbit_remote.mp4
```

A GPU remota, os caminhos, a instalação e os cuidados para não mexer na sessão
gráfica estão documentados em [`REMOTE_RENDER.md`](REMOTE_RENDER.md). Dados de
conexão e a chave SSH ficam em `credenciais.txt`. O render remoto usa Blender
4.5.9 e Eevee em modo headless; não precisa abrir a GUI.

## Benchmark local × remoto

A pasta [`benchmarks/forest_house/`](benchmarks/forest_house/README.md) contém
uma cena procedural de casa na clareira, 8 árvores, quatro bonequinhos KayKit e
câmera de drone em órbita.

Mesma cena, mesmo Blender, 1280×720, 32 amostras, 120 frames:

| | Local | Remoto |
|---|---:|---:|
| Render | 312,7 s | **65,2 s** |
| Por frame | 2,606 s | **0,543 s** |
| Render + encode | 315,9 s | **66,9 s** |

O nó remoto foi aproximadamente **4,8× mais rápido**. Detalhes, hardware,
metodologia e vídeos estão em
[`benchmarks/forest_house/README.md`](benchmarks/forest_house/README.md).

Também há a cena de bar em [`benchmarks/bar_pizza/`](benchmarks/bar_pizza/README.md):
interior de casa, mesa, pizza e quatro personagens, com dolly lateral seguido de
órbita na pizza. Nessa cena, 144 frames levaram **585,6 s** localmente e
**107,0 s** no nó remoto (~5,5× mais rápido).

Quatro personagens CC0 da KayKit estão incluídos. Para trocar o bonequinho:

```bash
./run.sh render --character Knight     # padrão
./run.sh render --character Mage
./run.sh render --character Barbarian
./run.sh render --character Rogue
./run.sh render --character none       # apenas o cubo
./run.sh gui --character Rogue         # abrir outro personagem na GUI
```

A configuração padrão gera **1280×720, 24 fps, 96 frames** (4 segundos),
Eevee com 32 amostras, incluindo dois ciclos de animação do personagem. Um
teste rápido de instalação/render pode ser feito em 854×480, 48 frames:

```bash
./run.sh render --width 854 --height 480 --fps 24 --frames 48 --samples 16
```

## Re-renderizar em alta resolução (sem editar arquivos)

```bash
./run.sh render --width 1920 --height 1080 --fps 30 --frames 240 --samples 64
```

Isso gera 8 segundos de órbita em Full HD. Largura e altura precisam ser pares
(exigência do `yuv420p` / H.264). Para trocar o motor:

```bash
./run.sh render --engine CYCLES --samples 96
```

## Onde ajustar os parâmetros

Edite **`./engine/config.py`** para mudanças permanentes:

| Parâmetro | Padrão | O que controla |
|---|---:|---|
| `WIDTH`, `HEIGHT` | `1280`, `720` | resolução do render |
| `FPS` | `24` | quadros por segundo |
| `TOTAL_FRAMES` | `96` | duração (frames ÷ FPS) |
| `ORBIT_RADIUS` | `10.5` | raio da órbita da câmera |
| `CAMERA_HEIGHT` | `3.83` | altura da câmera |
| `CAMERA_SHIFT_Y` | `0.06` | deslocamento de lente para enquadrar o personagem |
| `CAMERA_LENS_MM` | `50` | lente da câmera |
| `RENDER_ENGINE` | `EEVEE` | `EEVEE`, `CYCLES` ou `WORKBENCH` |
| `SAMPLES` | `32` | qualidade/amostras |
| `CHARACTER_NAME` | `Knight` | `Knight`, `Mage`, `Barbarian`, `Rogue` ou `none` |
| `CHARACTER_ANIMATION` | `Cheer` | ação KayKit usada em loop |
| `CHARACTER_SCALE` | `0.42` | tamanho do boneco sobre o cubo |
| `CHARACTER_LOOP_SECONDS` | `2.0` | duração de cada ciclo da animação |
| `CUBE_COLOR` | `#FF6B2C` | cor do cubo (hex sRGB) |
| `CUBE_METALLIC`, `CUBE_ROUGHNESS` | `0.18`, `0.27` | material PBR do cubo |
| `FLOOR_COLOR` | `#141820` | cor do chão |
| `VIDEO_FILENAME` | `cube_orbit.mp4` | nome do MP4 final |

As flags do CLI sobrepõem a configuração para uma execução apenas.

## Cena

- Cubo central chanfrado, malha com bevel de 5 segmentos e weighted normals.
- Material Principled BSDF com leve metalicidade e coat.
- Personagem chibi **KayKit** sobre o cubo: idle/cheer, espada, escudo, capacete
  e capa; os equipamentos alternativos ficam ocultos mas preservados no `.blend`.
- A animação do personagem é reescalada para ciclos inteiros da duração do
  vídeo e repetida com F-curve Cycles, então o loop fecha sem salto de pose.
- Piso grande e limpo para sombras e reflexos suaves.
- Luzes de área Key (quente), Fill (fria) e Rim (quente), todas apontando
  para o centro.
- Câmera `TRACK_TO` num `Empty` na origem, ancorada a um pivô que gira 360°.
  Um lens shift vertical abre espaço para o personagem sem mover o target.
- Chaves de rotação em `frame 1` (0°) e `frame N+1` (360°), interpolação
  linear, renderizando apenas `1..N`. Assim o último frame não duplica o
  primeiro e o loop não tem aceleração/desaceleração nas pontas.
- Identificador do Eevee resolvido automaticamente
  (`BLENDER_EEVEE_NEXT` no Blender 4.x, `BLENDER_EEVEE` no 5.x quando
  aplicável).

## Vídeo e fallback

`engine/video.py` usa `ffmpeg` do sistema com:

```
libx264 · -crf 18 · -pix_fmt yuv420p · -movflags +faststart
```

Se o `ffmpeg` não existir — ou falhar — a engine cai automaticamente para o
encoder interno do próprio Blender via Video Sequence Editor
(`engine/video_blender.py`), sem instalar dependências externas. Para forçar
um caminho: `--encoder ffmpeg` ou `--encoder blender`.

## Estrutura

```
.
├── .blender/                  # Blender oficial local (criado por install)
├── assets/
│   ├── README.md              # fontes abertas e como adicionar personagens
│   └── characters/kaykit-adventurers/
│       ├── Barbarian.glb
│       ├── Knight.glb
│       ├── Mage.glb
│       ├── Rogue.glb
│       ├── LICENSE.txt        # CC0 1.0
│       └── SOURCE.md
├── benchmarks/
│   ├── forest_house/          # cena casa/floresta + comparação local × GPU
│   └── bar_pizza/             # interior, mesa, pizza e bonequinhos
├── build/
│   └── scene.blend            # cena inspecionável e usada no render remoto
├── deploy/
│   ├── download_blender.py    # downloader em blocos para o nó remoto
│   ├── download_blender.sh
│   ├── install_blender_remote.sh
│   └── render_remote.sh       # cópia do render.sh do nó remoto
├── engine/
│   ├── __init__.py
│   ├── blender.py             # download, extração e localização do Blender
│   ├── character.py           # importação, acessórios e loop da animação
│   ├── cli.py                 # install / render / gui / clean
│   ├── config.py              # configurações centrais
│   ├── scene_cube_orbit.py    # construção da cena bpy
│   ├── video.py               # ffmpeg + fallback automático
│   └── video_blender.py       # encoder VSE via bpy
├── output/
│   ├── frames/frame_####.png  # frames do render local
│   ├── cube_orbit.mp4         # vídeo final local
│   └── cube_orbit_remote.mp4  # cópia do último render remoto
├── run.sh                     # wrapper executável
├── README.md
├── REMOTE_RENDER.md           # pipeline local/remoto e estado do nó GPU
└── CLAUDE.md                  # contexto resumido para sessões futuras
```

Os assets e licenças dos personagens estão documentados em
[`assets/README.md`](assets/README.md). O nó remoto, a GPU e os comandos de
render estão em [`REMOTE_RENDER.md`](REMOTE_RENDER.md); dados de conexão ficam
em `credenciais.txt`.

## Requisitos

- Python 3.10+ (somente biblioteca padrão).
- Linux x86_64/arm64, macOS x64/arm64 ou Windows x86_64.
- Internet apenas no primeiro `install`.
- Para `gui`: sessão gráfica disponível. Em servidor headless, use
  `./run.sh gui --build-only` para gerar o `.blend`.
- No pipeline local, nenhum pacote global é instalado.
- Para o pipeline remoto: Tailscale ativo e acesso SSH ao nó remoto. Os dados
  de conexão estão em `credenciais.txt`, fora do Git. O Blender 4.5.9 está
  instalado globalmente em `/opt/blender-4.5.9-linux-x64`; o render em si roda
  como o usuário remoto e não exige `sudo`. Detalhes em
  [`REMOTE_RENDER.md`](REMOTE_RENDER.md).

O Blender fixado é o **4.5.9 LTS**. Para trocar a versão, altere
`BLENDER_VERSION` em `engine/config.py` e rode `./run.sh install --force`.

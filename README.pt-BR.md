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

A pasta também contém o curta **Pay or Die** (`projects/Pay_or_die/`): quatro
capítulos Blender com narração ElevenLabs/Piper, pipeline Remotion de áudio e
documentação de sincronização. O fluxo completo, incluindo como **vibe-codar**
cena, animação, câmeras e roteiro, está na seção seguinte.

## Pay or Die — fluxo completo do curta

`projects/Pay_or_die/` é um curta de **3 min 43 s** montado a partir de quatro
capítulos Blender e 25 cenas de narração. O pipeline gera
`projects/Pay_or_die/pague_ou_morra.mp4` em **1280×720, 24 fps, 5.366 frames**,
H.264/AAC. Os mesmos passos servem para qualquer filme novo.

### Princípio central: o áudio é o relógio mestre

A narração é gerada primeiro e medida com `ffprobe`. Cada cena ganha uma
duração em frames e um `startFrame` acumulado em `meta.json`; as cenas Blender
são então re-timadas para esses números. **Nunca** edite frames à mão — mude o
roteiro e regenere o áudio.

```text
roteiro (video.config.json)
   └─ TTS (ElevenLabs ou Piper)
        └─ ffprobe mede cada arquivo
             └─ meta.json: segundos → frames → startFrame
                  └─ sync_chN.py re-tima o .blend e cria marcadores de câmera
                       └─ render 4 capítulos → concat → mux da narração
```

### 1. Pré-requisitos

- Blender 4.5.9 — `./.blender/` local ou o nó remoto com GPU (veja
  [`REMOTE_RENDER.md`](REMOTE_RENDER.md)).
- Node.js 18+ e `npm install`.
- `ffmpeg` e `ffprobe` no `PATH`.
- Para a voz final, uma chave ElevenLabs em um `.env` não versionado:

```bash
cp .env.example .env
chmod 600 .env
${EDITOR:-nano} .env      # preencha ELEVENLABS_API_KEY=sk_...
```

A chave só é necessária quando você muda a narração: os MP3 das cenas do Pay or
Die já estão versionados. Para um rascunho grátis e offline, use o Piper: não
precisa de chave. Os scripts apontam por padrão para uma instalação de
referência; defina `PIPER_BIN` e `PIPER_MODEL` no `.env` (veja `.env.example`)
ou passe `--piper-bin` / `--piper-model` se a sua estiver em outro lugar.

### Altamente recomendável: peça ao agente de IA para montar o toolchain

Montar isso à mão é sujeito a erro (pacotes do sistema, venv do Python,
registro do MCP, caminhos do Blender). O caminho recomendado é abrir o
repositório no **Claude Code, Codex ou outro agente de código** e pedir que ele
instale e valide tudo. Você só revisa os comandos e digita a senha do `sudo`
quando necessário.

O agente deve:

- garantir que o `ffmpeg` e o `ffprobe` estejam instalados **globalmente no
  sistema** (pelo gerenciador de pacotes, ex. `sudo apt install ffmpeg`); eles
  são necessários para medir a narração e codificar cada capítulo;
- instalar o Remotion localmente com `npm install`;
- instalar o Blender 4.5.9 dentro da pasta com `./run.sh install`;
- configurar o conector Blender MCP seguindo
  [`SETUP_BLENDER_MCP.md`](SETUP_BLENDER_MCP.md) (instalar o addon e registrar o
  servidor MCP; reiniciar a sessão do agente depois);
- instalar e configurar o Piper TTS local (venv Python + voz
  `pt_BR-faber-medium`) e gravar `PIPER_BIN` / `PIPER_MODEL` no `.env`.

Prompt sugerido:

> Monte este repositório de ponta a ponta. Instale o `ffmpeg` e o `ffprobe`
> globalmente no sistema se não existirem e confirme com `ffmpeg -version`.
> Instale o Remotion localmente com `npm install`. Instale o Blender 4.5.9
> dentro da pasta com `./run.sh install`. Configure o conector Blender MCP
> seguindo
> `SETUP_BLENDER_MCP.md`: instale o addon, registre o servidor MCP e me avise
> quando for preciso reiniciar a sessão. Instale e configure o Piper TTS local
> (venv Python + `pt_BR-faber-medium`) e grave `PIPER_BIN` e `PIPER_MODEL` no
> `.env`. Valide com `npm run typecheck`, `npx remotion compositions`,
> `./.blender/runtime/blender --version` e uma síntese curta do Piper. Não
> versione `.env`, `credenciais.txt` nem mídia gerada.

### 2. Escrever ou editar o roteiro

O roteiro fica em `src/videos/pay-or-die/video.config.json`. Cada item de
`scenes[]` tem `id`, `speaker`, `voiceId` opcional e o texto em `narration`. A
config define `fps` (24) e `paddingFrames` (6); ela **não** guarda durações.

### 3. Gerar e medir a narração

```bash
npm run audio -- pay-or-die          # ElevenLabs (consome créditos; usa cache)
npm run audio:local -- pay-or-die    # Piper (offline, grátis, uma voz)
```

Isso grava `public/videos/pay-or-die/audio/*.mp3` (ou `.wav` no Piper) e
reescreve `src/videos/pay-or-die/meta.json`. Arquivos existentes ≥ 4 KB são
reaproveitados; use `--force` só quando o texto mudar. Os 25 MP3 das cenas
deste filme são versionados, então o corte pode ser remontado sem novos
créditos de TTS. Rodar o TTS de novo sobrescreve os arquivos; rascunhos Piper
`.wav` e áudios de teste continuam ignorados.

### 4. Construir as quatro cenas sincronizadas

Cada capítulo tem um `.blend` de origem e um script `bpy` de sincronização. O
script define 24 fps, 1280×720, marcadores de câmera, ações re-timadas e salva
um arquivo `*_sync.blend` ao lado da cena de origem.

| Capítulo | `.blend` de origem | Script | Frames |
|---|---|---|---:|
| 1. A cobrança | `projects/burocratic_harassment/burocratic_harassment.blend` | `scripts/sync_ch1.py` | 1.377 |
| 2. A polícia | `projects/police_coercion/police_coercion.blend` | `scripts/sync_ch2.py` | 1.399 |
| 3. Os tanques | `projects/house_tank_repel/market_tanks.blend` | `scripts/sync_ch3.py` | 927 |
| 4. O bombardeio | `projects/house_bomb/house_bomb_sunset.blend` | `scripts/sync_ch4.py` | 1.663 |

```bash
for n in 1 2 3 4; do
  case $n in
    1) src=projects/burocratic_harassment/burocratic_harassment.blend ;;
    2) src=projects/police_coercion/police_coercion.blend ;;
    3) src=projects/house_tank_repel/market_tanks.blend ;;
    4) src=projects/house_bomb/house_bomb_sunset.blend ;;
  esac
  ./.blender/runtime/blender -b "$src" --python "scripts/sync_ch$n.py"
done
```

No nó remoto, troque `./.blender/runtime/blender` por
`/usr/local/bin/blender` e copie os `*_sync.blend` gerados.

### 5. Renderizar e codificar cada capítulo

Os scripts de sincronização deixam a cena em PNG. Renderize para uma pasta
temporária e codifique em H.264. Ajuste a lista `blends` se re-timar um
capítulo.

```bash
blends=(
  projects/burocratic_harassment/burocratic_harassment_sync.blend
  projects/police_coercion/police_coercion_sync.blend
  projects/house_tank_repel/market_tanks_sync.blend
  projects/house_bomb/house_bomb_sunset_sync.blend
)
for i in 0 1 2 3; do
  n=$((i + 1))
  out=/tmp/pay_or_die/ch$n
  mkdir -p "$out"
  ./.blender/runtime/blender -b "${blends[$i]}" -o "$out/frame_" -a
  ffmpeg -y -framerate 24 -start_number 1 -i "$out/frame_%04d.png" \
    -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
    -movflags +faststart -an "projects/Pay_or_die/chapters/ch$n.mp4"
done
```

### 6. Concatenar os capítulos

```bash
(cd projects/Pay_or_die/chapters && \
  ffmpeg -y -f concat -safe 0 -i concat.txt -c copy video_completo.mp4)
```

O `concat.txt` lista `ch1.mp4` … `ch4.mp4` relativos à própria pasta. O
resultado tem 5.366 frames / 223,58 s.

### 7. Concatenar a narração e fazer o mux

O filme tem **80 frames (3,333 s) de introdução silenciosa**: o carro da Receita
chega antes da primeira fala. Monte uma faixa de narração na ordem de
`meta.json`, preenchendo cada cena com silêncio até `durationInFrames / fps`
(assim a faixa tem exatamente `totalFrames / fps` segundos), e atrase o áudio
em 3,333 s:

```bash
node scripts/concat-audio.mjs pay-or-die \
  projects/Pay_or_die/narracao_completa.mp3

ffmpeg -y -i projects/Pay_or_die/chapters/video_completo.mp4 \
  -itsoffset 3.333 -i projects/Pay_or_die/narracao_completa.mp3 \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -shortest \
  projects/Pay_or_die/pague_ou_morra.mp4
```

Exportações opcionais para redes sociais (por exemplo, um corte vertical
1080×1920 a 1,3×) são geradas localmente a partir desse master. Todos os `.mp4`
são ignorados pelo Git; só scripts, `.blend` de origem e documentos são
versionados.

### Vibe-codar um filme novo

Você não precisa editar o Blender à mão. Descreva o resultado e deixe um agente
de código escrever os scripts `bpy` e o JSON. Bons prompts citam geometria,
personagens, iluminação, taxa de quadros e os planos de câmera, e pedem scripts
reproduzíveis (um de construção por cena, um de sincronização por capítulo).

**Pedir a cena**

> Crie uma cena Blender nova em `projects/minha_historia/` usando um script
> `bpy` salvo em `scripts/build_minha_historia.py`. Inclua [cenário, objetos e
> personagens de `assets/characters/kaykit-adventurers/`], [iluminação e clima]
> e um chão. Salve o `.blend`, configure 1280×720, 24 fps, Eevee, e faça o
> script ser idempotente para reconstruir a cena do zero.

**Pedir animação e troca de câmeras**

> Escreva `scripts/sync_minha_historia.py` para
> `projects/minha_historia/minha_historia.blend`. Configure 24 fps e 1280×720 e
> crie estes planos: frames 1–80 plano geral; 81–260 dois-shot na porta;
> 261–520 close no comerciante; 521–700 insert do papel. Use câmeras com
> `TRACK_TO` e marcadores de timeline em cada corte, re-time as ações
> existentes para esses intervalos e salve `minha_historia_sync.blend`. Mantenha
> o áudio como relógio mestre.

**Pedir um roteiro que atenda à sua ideia**

> Escreva um curta de 3–4 minutos sobre [sua ideia]. Use um narrador e dois
> personagens com vozes distintas. Mantenha o tom [seco / irônico / caloroso].
> Gere um `video.config.json` com `fps: 24`, `paddingFrames: 6` e um array
> `scenes[]` em que cada cena tem `id`, `speaker`, `voiceId` e `narration`. Não
> invente durações; a etapa de TTS as mede. Depois rode
> `npm run audio:local -- <slug>` para eu ouvir um rascunho grátis antes de
> gastar créditos da ElevenLabs.

**Iterar barato**

1. Gere um rascunho grátis com Piper (`npm run audio:local -- <slug>`).
2. Renderize apenas os 3–5 segundos alterados para conferir o timing.
3. Ajuste marcadores de câmera ou gestos no script de sincronização.
4. Quando o corte funcionar, regenere com ElevenLabs, renderize os capítulos
   finais, concatene e faça o mux da narração.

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

# Cube Orbit — self-contained Blender video engine

**English** | [Português](README.pt-BR.md)

A small, code-driven Blender pipeline that builds a stylized scene, animates a
camera, renders PNG frames, and encodes an MP4. It can run entirely from this
folder with a project-local Blender installation, or use a remote GPU machine
over SSH.

The repository also contains two scene-scale tests: a forest clearing with a
cabin and a bar interior with four characters and a pizza. See
[`benchmarks/`](benchmarks/) for the scenes and measured render times.

## What is included

- Procedural cube-and-knight scene, built with `bpy` (no manual Blender work).
- Four CC0 KayKit characters: Knight, Mage, Barbarian, and Rogue.
- PBR materials, a beveled hero cube, three-point studio lighting, and a
  360-degree linear camera orbit with a seamless loop.
- Deterministic scene generation and a local FFmpeg/VSE encoder.
- Forest and bar/pizza benchmark scenes.
- Optional remote rendering on a Linux GPU node.
- No Python packages outside the standard library and Blender's bundled `bpy`.
- **Pay or Die**, a four-chapter short film with a 25-scene narration track,
  synchronized Blender scenes, and a Remotion/ElevenLabs/Piper audio pipeline.

## Pay or Die — full short-film workflow

`projects/Pay_or_die/` is a complete **3 min 43 s** short built from four
Blender chapters and 25 narration scenes. The pipeline produces
`projects/Pay_or_die/pague_ou_morra.mp4` at **1280×720, 24 fps, 5,366 frames**,
H.264/AAC. The same steps work for any new film.

### Core principle: audio is the master clock

Narration is generated first and measured with `ffprobe`. Each scene gets a
duration in frames and an accumulated `startFrame` in `meta.json`; the Blender
scenes are then retimed to those numbers. Never hand-edit frame counts — change
the script and regenerate the audio.

```text
roteiro (video.config.json)
   └─ TTS (ElevenLabs or Piper)
        └─ ffprobe measures every file
             └─ meta.json: seconds → frames → startFrame
                  └─ sync_chN.py retimes the .blend and sets camera markers
                       └─ render 4 chapters → concat → mux narration
```

### 1. Prerequisites

- Blender 4.5.9 — local `./.blender/` or the remote GPU node (see
  [`REMOTE_RENDER.md`](REMOTE_RENDER.md)).
- Node.js 18+ and `npm install`.
- `ffmpeg` and `ffprobe` on `PATH`.
- For the final voice, an ElevenLabs key in an untracked `.env`:

```bash
cp .env.example .env
chmod 600 .env
${EDITOR:-nano} .env      # set ELEVENLABS_API_KEY=sk_...
```

The key is only needed when you change the narration: the Pay or Die scene MP3s
are already versioned. For a free, offline draft, use Piper instead and no key
is needed. The scripts default to a Piper install from a reference project; set
`PIPER_BIN` and `PIPER_MODEL` in `.env` (see `.env.example`) or pass
`--piper-bin` / `--piper-model` if yours lives elsewhere.

### Highly recommended: let an AI agent set up the toolchain

Setting this up by hand is error-prone (system packages, Python venv, MCP
registration, Blender paths). The recommended path is to open the repository in
**Claude Code, Codex, or another coding agent** and ask it to install and
validate everything. You only review the commands and enter any `sudo` password.

The agent should:

- ensure `ffmpeg` and `ffprobe` are installed **globally on the system**
  (system package manager, e.g. `sudo apt install ffmpeg`); they are required
  to measure the narration and encode every chapter;
- install Remotion locally with `npm install`;
- install Blender 4.5.9 inside the project at `./.blender/` with
  `./run.sh install`;
- configure the Blender MCP connector by following
  [`SETUP_BLENDER_MCP.md`](SETUP_BLENDER_MCP.md) (install the addon and register
  the MCP server; restart the agent session afterwards);
- install and configure the local Piper TTS (Python venv + the
  `pt_BR-faber-medium` voice) and write `PIPER_BIN` / `PIPER_MODEL` to `.env`.

Suggested prompt:

> Set up this repository end-to-end. Install `ffmpeg` and `ffprobe` globally
> on the system if they are missing, and confirm with `ffmpeg -version`.
> Install Remotion locally with `npm install`. Install Blender 4.5.9 inside
> the project at `./.blender/` with `./run.sh install`. Configure the Blender
> MCP connector by following
> `SETUP_BLENDER_MCP.md`: install the addon, register the MCP server, and tell
> me when to restart the session. Install and configure the local Piper TTS
> (Python venv + `pt_BR-faber-medium`) and put `PIPER_BIN` and `PIPER_MODEL` in
> `.env`. Validate with `npm run typecheck`, `npx remotion compositions`,
> `./.blender/runtime/blender --version`, and a short Piper synthesis. Do not
> commit `.env`, `credenciais.txt`, or generated media.

### 2. Write or edit the script

The script lives in `src/videos/pay-or-die/video.config.json`. Every entry in
`scenes[]` has an `id`, a `speaker`, an optional `voiceId`, and the `narration`
text. The config sets `fps` (24) and `paddingFrames` (6); it does **not** store
durations.

### 3. Generate and measure the narration

```bash
npm run audio -- pay-or-die          # ElevenLabs (uses credits; caches MP3s)
npm run audio:local -- pay-or-die    # Piper (offline, free, one voice)
```

This writes `public/videos/pay-or-die/audio/*.mp3` (or `.wav` with Piper) and
rewrites `src/videos/pay-or-die/meta.json`. Existing files ≥ 4 KB are reused;
add `--force` only when the text changed. The 25 scene MP3s used by this film
are versioned, so the cut can be rebuilt without new TTS credits. Rerunning the
TTS step overwrites them; Piper `.wav` drafts and test files stay ignored.

### 4. Build the four synchronized scenes

Each chapter has a source `.blend` and a `bpy` synchronization script. The
script sets 24 fps, 1280×720, camera markers, retimed actions, and saves a
`*_sync.blend` file next to the source scene.

| Chapter | Source `.blend` | Sync script | Frames |
|---|---|---|---:|
| 1. The tax notice | `projects/burocratic_harassment/burocratic_harassment.blend` | `scripts/sync_ch1.py` | 1,377 |
| 2. The police | `projects/police_coercion/police_coercion.blend` | `scripts/sync_ch2.py` | 1,399 |
| 3. The tanks | `projects/house_tank_repel/market_tanks.blend` | `scripts/sync_ch3.py` | 927 |
| 4. The bombing | `projects/house_bomb/house_bomb_sunset.blend` | `scripts/sync_ch4.py` | 1,663 |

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

On a remote node, replace `./.blender/runtime/blender` with
`/usr/local/bin/blender` and copy the `*_sync.blend` files.

### 5. Render and encode each chapter

The sync scripts leave the scene on PNG output. Render to a temporary folder
and encode H.264. Update the `blends` list if you rename a chapter.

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

### 6. Concatenate the chapters

```bash
(cd projects/Pay_or_die/chapters && \
  ffmpeg -y -f concat -safe 0 -i concat.txt -c copy video_completo.mp4)
```

`concat.txt` lists `ch1.mp4` … `ch4.mp4` relative to its own folder. The result
is 5,366 frames / 223.58 s.

### 7. Concatenate the narration and mux it

The film has an **80-frame (3.333 s) silent intro**: the tax car arrives before
the first line. Build one narration track in `meta.json` order, padding every
scene with silence to its `durationInFrames / fps` (so the track is exactly
`totalFrames / fps` seconds), then delay it by 3.333 s:

```bash
node scripts/concat-audio.mjs pay-or-die \
  projects/Pay_or_die/narracao_completa.mp3

ffmpeg -y -i projects/Pay_or_die/chapters/video_completo.mp4 \
  -itsoffset 3.333 -i projects/Pay_or_die/narracao_completa.mp3 \
  -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -shortest \
  projects/Pay_or_die/pague_ou_morra.mp4
```

Optional social exports (for example a 1080×1920 vertical cut at 1.3× speed)
are generated locally from this master. All `.mp4` files are ignored by Git;
only scripts, `.blend` sources, and documents are versioned.

### Vibe-coding a new film

You do not need to edit Blender by hand. Describe the result and let a coding
agent write the `bpy` scripts and the JSON. Good prompts name the geometry,
characters, lighting, frame rate, and camera beats, and ask for reproducible
scripts (one build script per scene, one sync script per chapter).

**Ask for the scene**

> Build a new Blender scene under `projects/my_story/` using a `bpy` script
> saved as `scripts/build_my_story.py`. Include [setting, props, and characters
> from `assets/characters/kaykit-adventurers/`], [lighting and mood], and a
> ground plane. Save the `.blend`, set 1280×720, 24 fps, Eevee, and make the
> script idempotent so the scene can be rebuilt from scratch.

**Ask for animation and camera changes**

> Write `scripts/sync_my_story.py` for `projects/my_story/my_story.blend`.
> Set 24 fps and 1280×720, then create these camera beats: frames 1–80 wide
> shot, 81–260 two-shot at the door, 261–520 close-up on the merchant, 521–700
> insert of the paper. Use `TRACK_TO` cameras and timeline markers for every
> cut, retime the existing actions to those ranges, and save
> `my_story_sync.blend`. Keep the audio as the master clock.

**Ask for a script that fits your idea**

> Write a 3–4 minute short about [your idea]. Use one narrator and two
> characters with distinct voices. Keep the tone [dry / ironic / warm]. Output
> a `video.config.json` with `fps: 24`, `paddingFrames: 6`, and a `scenes[]`
> array where each scene has `id`, `speaker`, `voiceId`, and `narration`. Do
> not invent durations; the TTS step measures them. Then run
> `npm run audio:local -- <slug>` so I can hear a free draft before spending
> ElevenLabs credits.

**Iterate cheaply**

1. Generate a free Piper draft (`npm run audio:local -- <slug>`).
2. Render only the changed 3–5 seconds to check timing.
3. Adjust camera markers or gestures in the sync script.
4. When the cut works, regenerate with ElevenLabs, render the final chapters,
   concatenate, and mux the narration.

## Requirements

### Local rendering

- **Python 3.10+** (standard library only; no `pip install` required).
- **Bash** for `run.sh` (Linux, macOS, WSL, or Git Bash).
- About **2 GB free disk space** for Blender and rendered frames.
- Internet on the first run to download Blender.
- A graphical display only if you want to use `./run.sh gui`.
- **FFmpeg is optional.** If it is missing or fails, the project encodes the MP4
  with Blender's built-in Video Sequence Editor.
- Supported Blender archive targets: Linux x86_64/arm64, macOS x64/arm64, and
  Windows x86_64. On Windows, run the shell commands from WSL or Git Bash.

The project pins **Blender 4.5.9 LTS** and downloads the official archive into
`./.blender/`. It does **not** install Blender system-wide for local rendering.

### Remote GPU rendering (optional)

- A Linux GPU machine reachable over Tailscale/SSH.
- `ffmpeg` on the remote node for the supplied remote MP4 scripts.
- One-time `sudo` access on the remote node to install Blender under `/opt`.
- The default render workflow runs as the remote user and does not need `sudo`.
- Connection details are kept in an untracked `credenciais.txt`. The tracked
  template is [`credenciais.example.txt`](credenciais.example.txt).

## Install system dependencies from the command line

Choose the section for your operating system. `ffmpeg` and Git are optional for
a basic local render, but `ffmpeg` is recommended.

### Debian / Ubuntu / WSL

```bash
sudo apt update
sudo apt install -y python3 git ffmpeg
```

### Fedora

```bash
sudo dnf install -y python3 git ffmpeg
```

### Arch Linux

```bash
sudo pacman -S --needed python git ffmpeg
```

### macOS

With Homebrew installed:

```bash
brew install python git ffmpeg
```

### Windows

The recommended path for the included shell scripts is WSL2 with Ubuntu, using
the Debian/Ubuntu commands above. If using Git Bash, install Python 3.10+ and
Git for Windows; FFmpeg is optional.

Verify the essentials:

```bash
python3 --version
git --version
ffmpeg -version | head -1       # optional
```

You do **not** need to install Blender or any Python package manually for local
rendering. The next section installs Blender inside the project.

## Full local installation from the command line

> **Much simpler with an AI coding agent:** If you open this repository in
> Claude Code, Codex, or Antigravity, installation is much simpler. The agent
> can run the install, render, and validation commands in the terminal for you.
> You only review/approve commands and enter any `sudo` password yourself.

### 1. Get the project

If it is already on disk, just enter its directory. Otherwise clone it when a
repository URL is available:

```bash
git clone <repository-url> cube-orbit
cd cube-orbit
chmod +x run.sh
```

### 2. Install the local Blender runtime

```bash
./run.sh install
```

This downloads the official Blender 4.5.9 archive into `./.blender/` and extracts
it there. If the binary already exists, it is reused without downloading again.
No root permissions are used.

Verify:

```bash
./.blender/runtime/blender --version
```

### 3. Render the video

```bash
./run.sh render
```

Outputs:

```text
output/frames/frame_0001.png ... frame_0096.png
output/cube_orbit.mp4
```

Verify the video:

```bash
ffprobe -v error \
  -show_entries format=duration,size \
  -show_entries stream=codec_name,width,height,pix_fmt,nb_frames \
  -of default=noprint_wrappers=1 \
  output/cube_orbit.mp4
```

### 4. Open the scene in Blender (optional)

```bash
./run.sh gui
```

The command regenerates `build/scene.blend` and opens Blender with the scene
loaded.

### 5. Clean generated files (optional)

```bash
./run.sh clean
```

This removes `output/` and `build/` but preserves `.blender/`. To remove the
local Blender runtime as well:

```bash
./run.sh clean --all
```

## Characters and configuration

Choose a character on the command line:

```bash
./run.sh render --character Knight      # default
./run.sh render --character Mage
./run.sh render --character Barbarian
./run.sh render --character Rogue
./run.sh render --character none        # cube only
./run.sh gui --character Mage
```

Edit `engine/config.py` for persistent changes such as resolution, FPS, frame
count, orbit radius, camera height, samples, cube color, and render engine.
Command-line flags override the file for one run:

```bash
./run.sh render \
  --width 1920 --height 1080 \
  --fps 30 --frames 240 \
  --samples 64
```

Width and height must be even for H.264/yuv420p output.

## Remote GPU rendering (optional)

Remote rendering reuses the scene generated locally. The remote machine needs
Blender 4.5.9, FFmpeg, and the scene/scripts copied into its render directory.
The provided setup and runner scripts are in [`deploy/`](deploy/); the detailed
operational runbook is in [`REMOTE_RENDER.md`](REMOTE_RENDER.md) (currently in
Portuguese).

### 1. Create local connection credentials

```bash
cp credenciais.example.txt credenciais.txt
chmod 600 credenciais.txt
${EDITOR:-nano} credenciais.txt
source ./credenciais.txt
```

Do not commit `credenciais.txt`; it is ignored by Git. The template contains
placeholders for the SSH alias, hostname, Tailscale IP, username, key path, and
remote directories.

### 2. Configure SSH access

Generate a dedicated key and copy its public half to the remote account:

```bash
ssh-keygen -t ed25519 -a 100 -f "$SSH_KEY" -N ''
ssh-copy-id -i "${SSH_KEY}.pub" "$SSH_ALIAS"
ssh "$SSH_ALIAS" 'hostname; whoami'
```

Make sure Tailscale is online on both machines. The SSH alias and host block
must match `credenciais.txt`.

### 3. Install Blender globally on the remote node

On the remote Debian/Ubuntu host, install its base tools if needed:

```bash
sudo apt update
sudo apt install -y python3 ffmpeg curl
```

The runbook and reference installer are in:

```text
REMOTE_RENDER.md
deploy/install_blender_remote.sh
deploy/render_remote.sh
```

At a high level, the remote node receives the official Blender archive and a
staging directory, then runs the installer once with an interactive `sudo`
session:

```bash
ssh -t "$SSH_ALIAS" \
  "sudo bash $REMOTE_HOME/cube_orbit_render_stage/install_blender_remote.sh"
```

The installer places Blender in `/opt/blender-4.5.9-linux-x64`, creates
`/usr/local/bin/blender`, and prepares the render directory. See
[`REMOTE_RENDER.md`](REMOTE_RENDER.md) for the exact staging layout and commands.

### 4. Render on the GPU

Generate the scene locally, copy it, render, and fetch the result:

```bash
source ./credenciais.txt
./run.sh gui --build-only
scp build/scene.blend "$SSH_ALIAS:$REMOTE_RENDER_DIR/scene.blend"
ssh "$SSH_ALIAS" "$REMOTE_RENDER_DIR/render.sh"
scp "$SSH_ALIAS:$REMOTE_RENDER_DIR/cube_orbit.mp4" \
    output/cube_orbit_remote.mp4
```

The remote render is headless (no `DISPLAY` required for the default Eevee
scene). The current remote runner is fixed at 24 fps and 96 frames; update its
constants if you change `TOTAL_FRAMES` or `FPS`.

## Benchmarks

### Forest clearing

[`benchmarks/forest_house/`](benchmarks/forest_house/) contains a cabin, eight
trees, four characters, and an orbiting drone camera.

| | Local | Remote |
|---|---:|---:|
| Hardware | Ryzen 3 3200G + Radeon Vega | Ryzen 5 1600X + Radeon RX 580 |
| 120 frames render | **312.7 s** | **65.2 s** |
| Render + encode | **315.9 s** | **66.9 s** |

### Bar and pizza

[`benchmarks/bar_pizza/`](benchmarks/bar_pizza/) contains an interior room, a
bar table with a pizza, four characters, a lateral camera move, and a final
orbit around the pizza.

| | Local | Remote |
|---|---:|---:|
| 144 frames render | **585.6 s** | **107.0 s** |
| Render + encode | **590.6 s** | **109.3 s** |

Both benchmarks use 1280×720, 24 fps, Eevee, and 32 samples. The remote machine
was about 4.8× to 5.5× faster for these workloads.

## Project layout

```text
.
├── assets/characters/kaykit-adventurers/  # four CC0 characters
├── benchmarks/
│   ├── forest_house/
│   └── bar_pizza/
├── deploy/                                # remote setup/render references
├── engine/                                # generation, CLI, render, encoding
├── projects/
│   ├── Pay_or_die/                        # four chapters, script, and docs
│   ├── burocratic_harassment/             # chapter 1 source scenes
│   ├── police_coercion/                   # chapter 2 source scenes
│   ├── house_tank_repel/                  # chapter 3 source scenes
│   └── house_bomb/                        # chapter 4 source scenes
├── scripts/                               # audio, sync, and concat helpers
│   ├── generate-audio.mjs                 # ElevenLabs / Piper + ffprobe
│   ├── sync_ch1.py … sync_ch4.py          # bpy retiming and camera markers
│   └── concat-audio.mjs                   # ffmpeg concat list from meta.json
├── src/videos/<slug>/                     # video.config.json and meta.json
├── public/videos/<slug>/audio/            # Pay or Die narration (versioned)
├── .blender/                              # local Blender (generated/ignored)
├── build/                                 # generated scene (ignored)
├── output/                                # frames and videos (ignored)
├── .env.example                           # tracked key template (no values)
├── .env                                   # real key (ignored, never commit)
├── credenciais.example.txt                # tracked credentials template
├── credenciais.txt                        # real data (ignored, never commit)
├── package.json                           # Remotion and audio scripts
├── README.pt-BR.md                        # Portuguese README
├── REMOTE_RENDER.md                       # remote runbook (Portuguese)
├── CLAUDE.md                              # internal agent context
└── run.sh
```

## Assets and licenses

The four characters are from the **KayKit Adventurers** pack by Kay Lousberg,
released under **CC0 1.0**. The original license and source notes are in
[`assets/README.md`](assets/README.md) and
[`assets/characters/kaykit-adventurers/`](assets/characters/kaykit-adventurers/).

## Troubleshooting

- **Blender GUI does not open:** use `./run.sh gui`; the wrapper disables audio
  startup with `-noaudio` to avoid a known headless/remote-session hang.
- **FFmpeg is missing:** local rendering still works through Blender's VSE
  encoder. Install FFmpeg only if you want the external encoder.
- **Remote SSH fails:** confirm Tailscale is online and the values in
  `credenciais.txt` match your `~/.ssh/config`.
- **Remote render has a different frame count:** update `EXPECTED_FRAMES` and
  `FPS` in the remote `render.sh` (or `deploy/render_remote.sh` before
  installing).
- **The remote node reuses an existing local Blender:** run
  `./.blender/runtime/blender --version`; `./run.sh install` reuses the runtime
  if present and `--force` performs a fresh installation. For the remote node,
  do not reinstall unless the machine was replaced.

## Security

- Never commit `credenciais.txt`, `.env`, private keys, or anything under
  `~/.ssh/`. The tracked templates contain only placeholders.
- The ElevenLabs key belongs in `.env` (mode 600). If a key ever reaches a
  commit, revoke it in the ElevenLabs dashboard and create a new one.
- All `.mp4` videos are ignored. The Pay or Die scene MP3s and the complete
  narration track are versioned; Piper `.wav` drafts, test audio, and other
  generated media stay ignored.
- Local rendering does not require root or global package installation.
- Remote Blender installation requires one-time `sudo`; rendering does not.

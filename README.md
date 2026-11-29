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
├── .blender/                              # local Blender (generated/ignored)
├── build/                                 # generated scene (ignored)
├── output/                                # frames and videos (ignored)
├── credenciais.example.txt                # tracked credentials template
├── credenciais.txt                        # real data (ignored, never commit)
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

- Never commit `credenciais.txt`, private keys, or anything under `~/.ssh/`.
- The template `credenciais.example.txt` contains only placeholders.
- Local rendering does not require root or global package installation.
- Remote Blender installation requires one-time `sudo`; rendering does not.

# Pipeline de render — local e remoto

Os dados de conexão do nó remoto (alias SSH, hostname, IP Tailscale, usuário,
chave e caminhos) **não ficam neste arquivo**. Eles estão em `credenciais.txt`,
que é ignorado pelo Git. Carregue-o antes dos comandos remotos:

```bash
source ./credenciais.txt
```

Este documento registra o pipeline e como repetir o fluxo em sessões futuras.
Se `credenciais.txt` não existir, copie o template versionado e preencha:

```bash
cp credenciais.example.txt credenciais.txt
chmod 600 credenciais.txt
```

Não invente valores sensíveis; peça os dados ao usuário quando necessário.

## Resumo

A cena é **gerada localmente** por scripts `bpy` e pode ser renderizada em dois
lugares:

- **Local:** pipeline autocontido desta pasta, usando o Blender em `./.blender/`.
- **Remoto:** nó dedicado na Tailscale com Blender 4.5.9 instalado globalmente e
  GPU AMD Radeon RX 580.

O nó remoto **não é um clone do repositório**. Ele recebe apenas uma cópia da
cena (`scene.blend`) e os scripts necessários para renderizar e codificar o MP4.
O código-fonte, os assets CC0 e a configuração da engine continuam sendo a
fonte de verdade nesta pasta local.

## Nó remoto

| Item | Valor |
|---|---|
| Conexão SSH | em `credenciais.txt` (não versionado) |
| Sistema | Debian GNU/Linux 13 (trixie), x86_64 |
| GPU | AMD Radeon RX 580 2048SP (Polaris 20 XL) |
| Blender | 4.5.9 LTS |
| Binário global | `/usr/local/bin/blender` → `/opt/blender-4.5.9-linux-x64/blender` |
| Render dir | `/renderizacoes/cubo_cavaleiro/` |
| Cena | `/renderizacoes/cubo_cavaleiro/scene.blend` |
| Saída | `/renderizacoes/cubo_cavaleiro/cube_orbit.mp4` |

O render Eevee foi validado em SSH **headless**, sem `DISPLAY`. A GPU é AMD;
`nvidia-smi`/CUDA não existem nessa máquina.

### Acesso SSH

As variáveis `SSH_ALIAS`, `REMOTE_USER`, `SSH_KEY` e os demais caminhos vêm de
`credenciais.txt`. O bloco `Host` correspondente já está em `~/.ssh/config`.

```bash
source ./credenciais.txt
ssh "$SSH_ALIAS" 'hostname; whoami; /usr/local/bin/blender --version | head -2'
```

Nunca coloque a chave privada, senhas, o conteúdo de `~/.ssh` ou o próprio
`credenciais.txt` no repositório.

### Conteúdo atual da pasta remota

```text
/renderizacoes/cubo_cavaleiro/
├── scene.blend
├── render.sh
├── tools/
│   └── video_blender.py
├── frames/
│   └── frame_0001.png ... frame_0096.png
├── cube_orbit.mp4
├── render.log
└── render.exit
```

O `render.sh` limpa frames antigos, renderiza com Blender em background,
confere a contagem e codifica o MP4 com `ffmpeg` (libx264, CRF 18, yuv420p,
faststart).

## Pipeline local

```bash
./run.sh install
./run.sh render
./run.sh gui
```

- `install` baixa o Blender 4.5.9 localmente para `./.blender/`.
- `render` gera os frames em `output/frames/` e o MP4 em `output/cube_orbit.mp4`.
- `gui` gera `build/scene.blend` e abre a interface local.
- Configuração central: `engine/config.py`.
- Assets dos quatro personagens CC0: `assets/characters/kaykit-adventurers/`.

Esse fluxo continua funcionando independentemente do nó remoto.

## Pipeline remoto — uso normal

Sempre carregue as credenciais no shell antes de executar os comandos:

```bash
source ./credenciais.txt
```

### 1. Atualizar a cena local

Sempre que mudar câmera, personagem, resolução, FPS, frames ou materiais no
código/configuração, gere uma nova cena local primeiro:

```bash
./run.sh gui --build-only
```

Exemplos com parâmetros diferentes:

```bash
./run.sh gui --build-only --character Mage

CUBE_ORBIT_WIDTH=1920 \
CUBE_ORBIT_HEIGHT=1080 \
CUBE_ORBIT_FPS=30 \
CUBE_ORBIT_FRAMES=240 \
./run.sh gui --build-only
```

O resultado é `build/scene.blend`.

### 2. Copiar a cena para a máquina remota

```bash
source ./credenciais.txt
scp build/scene.blend "$SSH_ALIAS:$REMOTE_RENDER_DIR/scene.blend"
```

A cena é autocontida: leva malha, materiais, rig, animação e a textura do
personagem empacotada. Não é necessário copiar os `.glb` nem o restante do
projeto.

### 3. Renderizar remotamente

```bash
source ./credenciais.txt
ssh "$SSH_ALIAS" "$REMOTE_RENDER_DIR/render.sh"
```

O script atual está ajustado para **24 fps e 96 frames**. Se você mudou FPS ou
`TOTAL_FRAMES`, ajuste estas duas variáveis em
`$REMOTE_RENDER_DIR/render.sh` antes de rodar:

```bash
FPS=24
EXPECTED_FRAMES=96
```

Mudar só a resolução (largura/altura) não exige alterar o script: o `ffmpeg`
lê as dimensões dos PNGs.

O log remoto fica em:

```text
$REMOTE_RENDER_DIR/render.log
$REMOTE_RENDER_DIR/render.exit
```

### 4. Trazer o MP4 para a pasta local

```bash
source ./credenciais.txt
scp "$SSH_ALIAS:$REMOTE_RENDER_DIR/cube_orbit.mp4" \
    output/cube_orbit_remote.mp4
```

### 5. Validar

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_frames \
  -show_entries format=duration,size \
  -of default=noprint_wrappers=1 \
  output/cube_orbit_remote.mp4
```

## Resultado validado

O último render remoto concluído gerou:

```text
1280x720
24 fps
96 frames
4.00 s
H.264 High / yuv420p
785.584 bytes
SHA-256: effd125b9b4efc9c098c4e180070b85d400a75990477f462dba4d2828e2e6eb3
```

Caminhos:

```text
remoto: $REMOTE_RENDER_DIR/cube_orbit.mp4
local:  output/cube_orbit_remote.mp4
```

O SHA-256 local e remoto foi conferido e é idêntico.

## Cena do personagem

O render remoto atual usa o **Knight** da KayKit, com a ação `Cheer` em loop.
Para trocar de personagem:

```bash
source ./credenciais.txt
./run.sh gui --build-only --character Mage
scp build/scene.blend "$SSH_ALIAS:$REMOTE_RENDER_DIR/scene.blend"
ssh "$SSH_ALIAS" "$REMOTE_RENDER_DIR/render.sh"
```

Os outros três personagens existem apenas no projeto local; o `.blend`
enviado ao remoto carrega o personagem escolhido.

## Instalação do nó remoto (recriação)

A instalação já está feita. Use esta seção somente se a máquina for reinstalada
ou trocada novamente. Os dados de usuário, home e conexão vêm de
`credenciais.txt`.

Scripts de referência nesta pasta:

```text
deploy/download_blender.py     # download retomável em blocos via curl
deploy/download_blender.sh     # wrapper do download
deploy/install_blender_remote.sh
deploy/render_remote.sh        # cópia do render.sh instalado no remoto
```

Procedimento resumido:

1. No remoto, manter o staging em `$REMOTE_HOME`:
   ```text
   $REMOTE_HOME/blender-4.5.9-linux-x64.tar.xz
   $REMOTE_HOME/cube_orbit_render_stage/scene.blend
   $REMOTE_HOME/cube_orbit_render_stage/render.sh
   $REMOTE_HOME/cube_orbit_render_stage/install_blender_remote.sh
   $REMOTE_HOME/cube_orbit_render_stage/tools/video_blender.py
   ```
   Copie para o staging o `scene.blend` gerado localmente e os scripts
   `deploy/install_blender_remote.sh`, `deploy/render_remote.sh` (como
   `render.sh`) e `engine/video_blender.py`.
2. Executar como `sudo` a partir do usuário remoto:
   ```bash
   sudo bash "$REMOTE_HOME/cube_orbit_render_stage/install_blender_remote.sh"
   ```
3. O script instala em `/opt`, cria o symlink global, cria
   `/renderizacoes/cubo_cavaleiro`, copia os arquivos e ajusta o dono para o
   usuário que executou o `sudo` (`SUDO_USER`).
4. Validar:
   ```bash
   /usr/local/bin/blender --version
   ls -l /renderizacoes/cubo_cavaleiro
   ```

O download oficial usado foi:

```text
https://download.blender.org/release/Blender4.5/blender-4.5.9-linux-x64.tar.xz
SHA-256: dcdc3eca6c9825bb35a8033b689c053f3cb5a9b0cd2a61b2eac2a49436b4ad3d
```

A rede remota é lenta e instável. Para arquivos grandes, use o downloader em
blocos e não um único `curl` com retry.

## GUI remota

Na sessão gráfica da própria máquina remota:

```bash
blender -noaudio /renderizacoes/cubo_cavaleiro/scene.blend
```

Ou, a partir da máquina local, usando os dados de `credenciais.txt`:

```bash
source ./credenciais.txt
ssh -t "$SSH_ALIAS" "$REMOTE_BLENDER -noaudio $REMOTE_RENDER_DIR/scene.blend"
```

Atalhos instalados no menu do usuário remoto:

```text
Blender 4.5.9
Cube Orbit
```

Arquivos:

```text
~/.local/share/applications/blender-4.5.9.desktop
~/.local/share/applications/cube-orbit-blender.desktop
```

O atalho `Cube Orbit` já abre a cena com `-noaudio`. O áudio não é necessário
para esta cena e já causou travamento de inicialização em SSH/GUI neste
ambiente.

**Cuidado:** o usuário ajustou manualmente resolução, escala e ícones da sessão
gráfica. Não altere `xrandr`, escala ou tema sem pedir. O ajuste de 1920×1080
foi revertido porque bagunçou o layout.

## Troubleshooting

- **SSH dá timeout:** confira `tailscale status`; a conexão remota pode oscilar.
  Tente novamente. O nó antigo foi desativado após falha de SSD; use apenas o
  nó atual definido em `credenciais.txt`.
- **Render não gera MP4:** leia `render.log` e `render.exit` em
  `$REMOTE_RENDER_DIR`.
- **Contagem de frames diferente:** ajuste `EXPECTED_FRAMES` no `render.sh`
  remoto ou no `deploy/render_remote.sh` antes de instalar.
- **GUI não abre:** use `-noaudio`.
- **Eevee:** o render headless funciona via SSH sem `DISPLAY`; não é preciso
  abrir a GUI para renderizar.
- **Cena desatualizada no remoto:** regenere localmente e copie `scene.blend`
  novamente. O remoto não acompanha mudanças no código automaticamente.

## Segurança

- A chave privada está no caminho definido em `SSH_KEY`, fora do repositório.
- Não há senha de `sudo` armazenada no projeto.
- O Blender global e `/renderizacoes` exigem `sudo` na instalação; o render em si
  roda como o usuário remoto e não precisa de root.
- `credenciais.txt` está no `.gitignore`; não versione esse arquivo, chaves ou o
  `.tar.xz` do Blender.

## Checklist para a próxima sessão

1. `source ./credenciais.txt` e `ssh "$SSH_ALIAS" 'echo ok'` para confirmar que
   o nó está online.
2. Confirmar que a cena remota é a versão desejada; se não, regenerar localmente
   e copiar.
3. Rodar o render remoto:
   ```bash
   ssh "$SSH_ALIAS" "$REMOTE_RENDER_DIR/render.sh"
   ```
4. Validar o MP4 com `ffprobe`.
5. Copiar o resultado para `output/cube_orbit_remote.mp4`.

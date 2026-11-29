# Contexto do projeto — Cube Orbit

Os dados de conexão do nó remoto (alias SSH, hostname, IP Tailscale, usuário,
chave e caminhos) ficam em **`credenciais.txt`**, que é ignorado pelo Git.
Carregue esse arquivo antes de executar os comandos remotos:

```bash
# Se ainda não existir:
cp credenciais.example.txt credenciais.txt
chmod 600 credenciais.txt
# Depois de preencher:
source ./credenciais.txt
```

Este arquivo é para sessões futuras do Claude Code. Antes de operar o render
remoto, leia também `REMOTE_RENDER.md` e use o template
`credenciais.example.txt` como referência.

## O projeto

Mini-engine Blender 4.5.9 auto-contida que gera uma cena 3D com um cubo
chanfrado, um cavaleiro CC0 da KayKit animado em loop e uma câmera orbitando
360°. A cena é construída via `bpy`, não manualmente.

- Pipeline local: `./run.sh install`, `./run.sh render`, `./run.sh gui`.
- Configuração central: `engine/config.py`.
- Personagens CC0 locais: `assets/characters/kaykit-adventurers/`.
- Documentação do render remoto: `REMOTE_RENDER.md`.
- Vídeo local: `output/cube_orbit.mp4`.
- Cópia do último render remoto: `output/cube_orbit_remote.mp4`.
- Benchmark florestal comparativo em `benchmarks/forest_house/`: a mesma cena
  de 120 frames levou 312,7 s localmente e 65,2 s no nó remoto (~4,8× mais rápido).
- Teste de integração bar/pizza em `benchmarks/bar_pizza/`: 144 frames, dolly
  lateral e órbita na pizza; 585,6 s localmente e 107,0 s no remoto.

## Nó remoto

- **Dados de conexão e chave SSH:** consulte `credenciais.txt` (não versionado).
- Debian 13, GPU AMD Radeon RX 580 2048SP.
- Blender global: `/usr/local/bin/blender` →
  `/opt/blender-4.5.9-linux-x64/blender`.
- Pasta de render: definida em `$REMOTE_RENDER_DIR`.
- Saída remota: `$REMOTE_RENDER_DIR/cube_orbit.mp4`.
- O render roda como o usuário remoto e **não precisa de sudo**. A instalação
  global já está feita.

Estado validado: 1280×720, 24 fps, 96 frames, 4 s, H.264/yuv420p. A GPU
renderiza Eevee em modo headless via SSH, sem `DISPLAY`; a média foi ~0,5 s por
frame depois do primeiro frame.

## Regras e cuidados

- O remoto **não é um clone do repo**. Ele tem apenas `scene.blend`, `render.sh`,
  `tools/video_blender.py`, frames e o MP4. Mudanças no código/config local
  exigem regerar e copiar a cena.
- O `render.sh` remoto está fixo em **24 fps e 96 frames**. Se mudar FPS ou
  `TOTAL_FRAMES`, ajuste essas constantes no script remoto antes de renderizar.
- Não altere resolução, escala, tema ou tamanho de ícones da sessão gráfica
  remota sem pedir. O usuário ajustou a interface manualmente; uma tentativa de
  mudar para 1920×1080 bagunçou o layout e foi revertida.
- A rede remota é lenta/instável. Prefira transferir apenas o `.blend` (~2 MB);
  não rebaixe o Blender sem necessidade.
- O nó antigo foi desativado após uma falha catastrófica de SSD; use apenas o
  nó atual definido em `credenciais.txt`.
- Nunca coloque chaves privadas, senhas, o conteúdo de `~/.ssh` ou o próprio
  `credenciais.txt` no Git.
- O usuário prefere respostas em português.

## Comandos usuais

Atualizar a cena e renderizar na GPU remota:

```bash
source ./credenciais.txt
./run.sh gui --build-only
scp build/scene.blend "$SSH_ALIAS:$REMOTE_RENDER_DIR/scene.blend"
ssh "$SSH_ALIAS" "$REMOTE_RENDER_DIR/render.sh"
scp "$SSH_ALIAS:$REMOTE_RENDER_DIR/cube_orbit.mp4" \
    output/cube_orbit_remote.mp4
```

Render local:

```bash
./run.sh render
```

Abrir a cena na GUI remota:

```bash
source ./credenciais.txt
ssh -t "$SSH_ALIAS" "$REMOTE_BLENDER -noaudio $REMOTE_RENDER_DIR/scene.blend"
```

Há também os atalhos de menu `Blender 4.5.9` e `Cube Orbit` na sessão gráfica
remota.

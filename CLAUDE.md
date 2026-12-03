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

## Remotion e áudio

A pasta também tem Remotion local (`package.json`, `src/`) e o pipeline de
áudio portado de `/home/zeloko/videos_bitcoin_memes` (original em
`/home/zeloko/videos_bitcoin_memes` e `/home/zeloko/Videos_institucionais_hexarcs`;
o fluxo foi analisado em 2026-12-02).

**Princípio central:** o áudio é a fonte da verdade do tempo. Mede-se cada
arquivo (ffprobe) e o vídeo se ajusta; nunca fixe duração por cena à mão.

```
roteiro (texto)
   ├─ ElevenLabs (API paga)  ──> MP3 44100 Hz, 128 kbps
   └─ Piper (local/offline)  ──> WAV 22050 Hz, mono
        │
        ├─ ffprobe mede a duração
        ├─ duração → frames: ceil(segundos × fps) + paddingFrames
        ├─ startFrame/startSeconds acumulados cena a cena
        └─ meta.json gravado
             │
             └─ Remotion: <Audio src={staticFile(...)} /> + <Series>
                com durationInFrames vindo do meta
```

### Comandos

```bash
npm run studio                    # Remotion Studio
npm run audio -- <slug>           # narração ElevenLabs (usa .env)
npm run audio:local -- <slug>     # narração Piper local/offline
npm run audio -- <slug> --engine=piper   # equivalente ao :local
npm run audio -- <slug> --force   # regera mesmo se os arquivos já existirem
npm run render                    # render de teste HelloRemotion
npm run typecheck                 # tsc --noEmit
```

Scripts npm completos:

```json
{
  "audio": "node scripts/generate-audio.mjs",
  "audio:local": "node scripts/generate-audio.mjs --engine=piper",
  "audio:elevenlabs": "node scripts/generate-audio.mjs --engine=elevenlabs",
  "studio": "remotion studio src/index.ts",
  "compositions": "remotion compositions src/index.ts",
  "render": "remotion render src/index.ts HelloRemotion out/hello-remotion.mp4",
  "typecheck": "tsc --noEmit"
}
```

### Config por vídeo — `src/videos/<slug>/video.config.json`

```json
{
  "id": "MeuVideo",
  "slug": "meu-video",
  "title": "Meu vídeo",
  "width": 1280,
  "height": 720,
  "fps": 30,
  "paddingFrames": 12,
  "audioDir": "videos/meu-video/audio",
  "metaFile": "src/videos/meu-video/meta.json",
  "output": "out/meu-video.mp4",
  "voice": {"id": "JBFqnCBsd6RMkjVDRZzb", "model": "eleven_multilingual_v2"},
  "outro": {"frames": 60},
  "tts": {"engine": "piper", "lengthScale": 1.0, "sentenceSilence": 0.25},
  "scenes": [
    {"id": "cena1", "narration": "Texto falado da primeira cena."},
    {"id": "cena2", "narration": "Texto falado da segunda cena."}
  ]
}
```

- `audioDir` (opcional) padrão: `videos/<slug>/audio` dentro de `public/`.
- `metaFile` (opcional) padrão: `src/videos/<slug>/meta.json`.
- `tts.engine` define o motor; `--engine=...` na linha de comando vence a config.
- `fps` padrão 30; `paddingFrames` padrão **12** (≈ 0,4 s a 30 fps) para respiro;
  `outro.frames` padrão **60** somado no fim.
- O bloco `tts` é opcional e só é usado pelo Piper.

### Saída do script

1. cria `public/videos/<slug>/audio/`;
2. gera cada cena com escrita atômica (`.part` + `rename`; mínimo 4096 bytes);
3. mede com `ffprobe`: `seconds → durationInFrames = ceil(seconds × fps) + paddingFrames`;
4. acumula `startFrame`/`startSeconds` cena a cena;
5. grava `src/videos/<slug>/meta.json` com cenas, inícios e total.

Saída típica:

```
▶ Gerando cena1.wav ...
  ✓ cena1.wav (169.5 KB)
  ⏱ 3.94s -> 131 frames @ 30fps (+12)
...
✓ src/videos/meu-video/meta.json atualizado
```

Formato do `meta.json` (schemaVersion 2):

```json
{
  "schemaVersion": 2,
  "slug": "meu-video",
  "fps": 30,
  "paddingFrames": 12,
  "outroFrames": 60,
  "engine": "elevenlabs",
  "modelId": "eleven_multilingual_v2",
  "voiceId": "JBFqnCBsd6RMkjVDRZzb",
  "generatedAt": "2026-12-02T16:10:53.640Z",
  "narrationFrames": 1783,
  "totalFrames": 1843,
  "totalSeconds": 61.433,
  "scenes": [
    {
      "id": "cena1",
      "file": "audio/cena1.mp3",
      "durationSeconds": 6.818,
      "durationInFrames": 217,
      "startFrame": 0,
      "startSeconds": 0
    }
  ]
}
```

No Piper, o meta registra `engine: "piper"`, `voiceId` = nome do modelo (ex.:
`pt_BR-faber-medium`), `lengthScale` e `sentenceSilence`.

### ElevenLabs

- Variável: `ELEVENLABS_API_KEY` (segredo, começa com `sk_`).
- Arquivo: `.env` nesta pasta (permissão **600**, ignorado pelo Git; o
  `.gitignore` cobre `.env` e `.env.*`). O script também tenta `../.env` da
  pasta pai como fallback.
- **Nunca** versione, transcreva em `.md` ou cole a chave em documentos. IDs de
  voz/modelo são públicos e podem ser documentados; a key não.
- `ELEVENLABS_VOICE_ID` (opcional) sobrescreve a voz da config.
- Voz padrão: `JBFqnCBsd6RMkjVDRZzb` (George — "storyteller").
- Modelo padrão do pipeline: `eleven_multilingual_v2`. O teste rápido `tts.mjs`
  usa `eleven_v4`.
- Formato de saída: `mp3_44100_128` (MP3 44,1 kHz, 128 kbps mono).
- `voiceSettings`: `stability 0.45`, `similarityBoost 0.8`, `style 0.12`,
  `useSpeakerBoost true`, `speed 1.0`.
- Resiliência/custo: até **4 tentativas** por cena com espera `1,5 s ×
  tentativa`; MP3 existente ≥ 4096 bytes **não** é regerado (economiza
  créditos) — `--force` força; erros HTTP são impressos
  (`err.statusCode ?? err.status`).

### Piper — TTS local/offline

Sem chave, sem créditos, sem enviar texto para fora. Binário e vozes continuam
nos projetos institucionais e são usados por caminho absoluto:

```bash
PIPER=/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/venv/bin/piper
VOICE=/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/voices/pt_BR-faber-medium.onnx

echo "Seu texto em português." | "$PIPER" -m "$VOICE" -f out/narracao.wav \
  --length-scale 1.0 --sentence-silence 0.25
```

- Pacote: `piper-tts` **1.8.0**; runtime `onnxruntime`; voz PT-BR
  `pt_BR-faber-medium.onnx` (~63 MB); voz EN `en_US-lessac-medium.onnx`
  (~61 MB). Saída: WAV PCM **22 050 Hz mono**.
- O texto entra por **stdin**; o WAV sai em `-f`. Timeout de segurança:
  **180 s** por chamada.
- `--length-scale`: `1.0` normal, `< 1.0` mais rápido (institucional usa `0.98`;
  slogan `0.90`). `--sentence-silence`: pausa entre frases (padrão `0.25`).
- No Node, `scripts/generate-audio.mjs` usa `child_process.spawn` com `.part.wav`
  + rename atômico, e valida `lengthScale > 0` e WAV ≥ 4096 bytes.
- Resolução de caminhos, em ordem de prioridade:
  1. `--piper-bin=` / `--piper-model=`;
  2. `PIPER_BIN` / `PIPER_MODEL` no ambiente ou `.env`;
  3. bloco `tts` da config (`piperBin`/`bin`, `model`);
  4. defaults do código (caminhos do projeto institucional acima).
- Se precisar reinstalar: `python3 -m venv tools/venv`,
  `tools/venv/bin/pip install piper-tts`, e baixar `.onnx` + `.onnx.json` de
  `rhasspy/piper-voices` (`pt_BR/faber/medium`).

### Consumo no Remotion

Padrão: áudio estático em `public/`, referenciado por `staticFile()` dentro de
`<Audio>`, com a composição durando o total do meta.

```tsx
import {AbsoluteFill, Audio, Series, staticFile} from 'remotion';

<AbsoluteFill>
  <Series>
    {meta.scenes.map((sceneMeta) => (
      <Series.Sequence
        key={sceneMeta.id}
        durationInFrames={sceneMeta.durationInFrames}
      >
        {/* visual da cena */}
        <Audio src={staticFile(sceneMeta.file)} />
      </Series.Sequence>
    ))}
  </Series>
</AbsoluteFill>
```

Registre a composição com `durationInFrames={meta.totalFrames}` e
`fps={meta.fps}`. Render por script (`scripts/render-video.mjs`):

```
npx remotion render src/index.ts <CompositionId> <output> \
  --codec=h264 --crf=17 --pixel-format=yuv420p --audio-codec=aac \
  --concurrency=2
```

### Pipeline portado nesta pasta

| Arquivo | Conteúdo |
|---|---|
| `package.json` | Remotion **4.0.547**, React **19.3.1**, TypeScript 5.9.3, `@elevenlabs/elevenlabs-js` ^2.81.0 |
| `package-lock.json` | lockfile do `npm install` |
| `tsconfig.json` | ES2022, `jsx: react-jsx`, `strict`, `noEmit` |
| `remotion.config.ts` | JPEG 92, `overwriteOutput`, concorrência 2 |
| `src/index.ts` | `registerRoot(RemotionRoot)` |
| `src/Root.tsx` | composição `HelloRemotion` (1280×720, 30 fps, 150 frames) |
| `src/HelloRemotion.tsx` | composição de teste com spring/fade |
| `scripts/generate-audio.mjs` | ElevenLabs ou Piper + ffprobe + `meta.json` |
| `.env` | `ELEVENLABS_API_KEY` (600, gitignored) |
| `.gitignore` | cobre `.env`, `output/`, `*.mp4`, `node_modules/`, `out/`, `.remotion/`, `*.tsbuildinfo` |

Verificações já feitas: `npm run typecheck` passa; `remotion compositions`
lista `HelloRemotion 30 1280x720 150 (5.00 sec)`; render gerou o MP4; Piper
testado ponta a ponta (2 cenas: 3,94 s → 131 frames, 3,46 s → 116 frames,
total 307 frames); chave ElevenLabs validada com
`GET https://api.elevenlabs.io/v1/user/subscription` → HTTP 200 (sem gastar
créditos).

### Armadilhas

- **Créditos:** ElevenLabs é pago. Só use `--force` quando a narração mudar.
- **Silêncio nas pontas:** o Piper costuma deixar silêncio no início/fim; o
  projeto institucional remove com `ffmpeg silenceremove` (início + `areverse`
  + `silenceremove` + `areverse`), mas o pipeline Node não remove — o
  `paddingFrames` compensa.
- **Taxas de amostra:** Piper 22 050 Hz, ElevenLabs 44 100 Hz. O Remotion lida
  com as duas; não assuma uma taxa fixa em processamento externo.
- **Escrita atômica:** `.part` + `rename` e rejeição de arquivos < 4096 bytes
  evitam áudio truncado no render.
- **`ffprobe` é obrigatório** no caminho ElevenLabs (aqui: ffmpeg/ffprobe 7.1.5
  no Debian 13).
- **Texto é a fonte única:** edite o roteiro e rode o script; não ajuste frames
  à mão.
- **Não versione áudio grande nem `.env`.**

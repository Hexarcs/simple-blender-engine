# Pipeline de áudio dos projetos de referência (Remotion + ElevenLabs + Piper)

Análise feita em **2026-12-02** nos projetos:

- `/home/zeloko/videos_bitcoin_memes` — SatoshiBricks / Bitcoin Stories (Remotion 4.0.547, React 19).
- `/home/zeloko/Videos_institucionais_hexarcs` — vídeos institucionais (Remotion 4.0.547, React 18), com Piper local.

O objetivo deste documento é registrar **como o áudio é gerado, medido e sincronizado**,
quais **chaves/IDs** são usados e **como funciona o TTS local (Piper)** — para reproduzir
o mesmo fluxo nesta pasta (`videos_blender_hexarcs`), que já tem Remotion instalado.

---

## 1. Visão geral do fluxo

```
roteiro (texto)
   │
   ├─ ElevenLabs (API paga)  ──> MP3 44100 Hz, 128 kbps
   └─ Piper (local/offline)  ──> WAV 22050 Hz, mono
   │
   ├─ ffprobe mede a duração de cada arquivo
   ├─ duração vira frames: ceil(segundos × fps) + paddingFrames
   ├─ startFrame/startSeconds são acumulados cena a cena
   └─ meta.json (ou narration.json) é gravado
        │
        └─ Remotion: <Audio src={staticFile(...)} /> + <Series>
           com durationInFrames vindo do meta
```

Os dois projetos usam a mesma ideia: **o áudio é a fonte da verdade do tempo**.
Nada de duração fixa por cena — mede-se o arquivo e o vídeo se ajusta.

---

## 2. ElevenLabs — pipeline do projeto Bitcoin Memes

### 2.1 Onde fica a chave

| Item | Valor |
|---|---|
| Variável | `ELEVENLABS_API_KEY` |
| Arquivo original | `/home/zeloko/videos_bitcoin_memes/.env` |
| Cópia portada | `/home/zeloko/videos_blender_hexarcs/.env` |
| Permissão | `-rw-------` (600) nas duas |
| Tamanho | 71 bytes (uma linha) |
| Formato | começa com `sk_` |
| Git | ignorado (`.gitignore` contém `.env` e `.env.*`) |
| Fallback | `scripts/generate-audio.mjs` também tenta ler `../.env` da pasta pai |

> **A chave secreta não foi transcrita neste documento de propósito.** Ela continua
> apenas no `.env` do projeto original. Qualquer `.md` pode acabar versionado; colar
> a chave aqui vazaria um segredo pago. Para usar nesta pasta, copie o arquivo
> (veja a seção 7).

Variáveis relacionadas, ambas **opcionais**:

- `ELEVENLABS_VOICE_ID` — sobrescreve a voz definida em `voice.id` na config.
- Não há chave para o Piper: ele é 100% local.

### 2.2 IDs públicos (não são segredo)

| ID | Valor | Uso |
|---|---|---|
| Voz padrão | `JBFqnCBsd6RMkjVDRZzb` | George — "storyteller", voz padrão em `generate-audio.mjs` e nos configs |
| Modelo padrão do pipeline | `eleven_multilingual_v2` | `DEFAULT_MODEL_ID` em `generate-audio.mjs` |
| Modelo do teste rápido | `eleven_v4` | usado só em `tts.mjs` (frase "Hi, I'm ElevenLabs…") |
| Formato de saída | `mp3_44100_128` | MP3 44,1 kHz, 128 kbps mono |
| Voice ID de exemplo no config | `JBFqnCBsd6RMkjVDRZzb` | bloco `voice` dos `video.config.json` |

### 2.3 Chamada da API

Implementada em `scripts/generate-audio.mjs` com `@elevenlabs/elevenlabs-js`:

```js
const client = new ElevenLabsClient({apiKey: process.env.ELEVENLABS_API_KEY});
const audio = await client.textToSpeech.convert(voiceId, {
  text: scene.narration,
  modelId: 'eleven_multilingual_v2',
  outputFormat: 'mp3_44100_128',
  voiceSettings: {
    stability: 0.45,
    similarityBoost: 0.8,
    style: 0.12,
    useSpeakerBoost: true,
    speed: 1.0,
  },
});
```

O stream da resposta é gravado em `.part.mp3`, medido e só então renomeado para o
nome final (escrita atômica). Se o arquivo tiver menos de 4096 bytes, é considerado
suspeito e a tentativa falha.

### 2.4 Resiliência e custo

- Até **4 tentativas** por cena, com espera de `1,5 s × tentativa`.
- Se o MP3 já existe e tem ≥ 4096 bytes, **não regera** (economiza créditos).
  `--force` força a regeração.
- Erros de status HTTP são impressos (`err.statusCode ?? err.status`).
- `--engine=elevenlabs` (padrão) ou `--engine=piper`/`--local`.

### 2.5 Do áudio para os frames

No mesmo script, depois de gerar/validar a cena:

```js
const seconds = await probeDuration(outputPath);        // ffprobe
const durationInFrames = Math.ceil(seconds * fps) + paddingFrames;
```

- `fps` vem da config (`fps ?? 30`).
- `paddingFrames` padrão **12** (≈ 0,4 s a 30 fps) para respiro entre cenas.
- `outro.frames` (padrão 60) é somado no fim.
- Cada cena recebe `startFrame`/`startSeconds` acumulados.

Formato do `meta.json` gerado (`schemaVersion: 2`). Metas antigos podem não ter
`engine`/`lengthScale`/`sentenceSilence`; o gerador atual grava esses campos.

```json
{
  "schemaVersion": 2,
  "slug": "lojista-sem-split-payment",
  "fps": 30,
  "paddingFrames": 12,
  "outroFrames": 60,
  "engine": "elevenlabs",
  "modelId": "eleven_multilingual_v2",
  "voiceId": "JBFqnCBsd6RMkjVDRZzb",
  "generatedAt": "2026-11-26T16:10:53.640Z",
  "narrationFrames": 1783,
  "totalFrames": 1843,
  "totalSeconds": 61.433,
  "scenes": [
    {
      "id": "lojista_cena1",
      "file": "audio/lojista_cena1.mp3",
      "durationSeconds": 6.818,
      "durationInFrames": 217,
      "startFrame": 0,
      "startSeconds": 0
    }
  ]
}
```

### 2.6 Estrutura da config por vídeo

`src/videos/<slug>/video.config.json` concentra o roteiro e a voz:

```json
{
  "id": "AComanda",
  "slug": "a-comanda",
  "width": 1080,
  "height": 1920,
  "fps": 30,
  "paddingFrames": 12,
  "audioDir": "videos/a-comanda/audio",
  "metaFile": "src/videos/a-comanda/meta.json",
  "output": "out/a-comanda.mp4",
  "voice": {
    "id": "JBFqnCBsd6RMkjVDRZzb",
    "model": "eleven_multilingual_v2"
  },
  "outro": {"frames": 60},
  "scenes": [
    {"id": "pedido", "narration": "No bar do Ademir, Nina pede uma limonada…"}
  ],
  "tts": {
    "engine": "piper",
    "piperBin": "/caminho/piper",
    "model": "/caminho/voz.onnx",
    "lengthScale": 1.0,
    "sentenceSilence": 0.25
  }
}
```

O bloco `tts` é opcional e só é usado pelo motor Piper.

### 2.7 Scripts npm do projeto de referência

```json
{
  "audio": "node scripts/generate-audio.mjs",
  "audio:local": "node scripts/generate-audio.mjs --engine=piper",
  "audio:elevenlabs": "node scripts/generate-audio.mjs --engine=elevenlabs",
  "render:video": "node scripts/render-video.mjs",
  "tts": "node tts.mjs"
}
```

Uso:

```bash
npm run audio -- lojista-sem-split-payment
npm run audio -- a-comanda --engine=piper --force
npm run validate -- lojista-sem-split-payment
npm run render:video -- lojista-sem-split-payment
```

---

## 3. Piper — TTS local/offline

### 3.1 O que está instalado

Piper é um TTS neural local, **sem chave de API, sem créditos e sem enviar texto
para fora**. Instalação encontrada na máquina:

| Item | Caminho/versão |
|---|---|
| Pacote | `piper-tts` **1.8.0** (repositório `OHF-voice/piper1-gpl`) |
| Ambiente | `/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/venv` |
| Binário | `.../tools/venv/bin/piper` |
| Python do venv | `python3` → `/usr/bin/python3` (3.13) |
| Runtime | `onnxruntime` (há `onnxruntime_test` no venv) |
| Voz PT-BR | `.../explainer_video_kix/tools/voices/pt_BR-faber-medium.onnx` (~63 MB) |
| Voz EN | `.../video_lightning/video/tools/voices/en_US-lessac-medium.onnx` (~61 MB) |
| Sample rate | 22 050 Hz, mono |
| Origem das vozes | repositório oficial `rhasspy/piper-voices` (Hugging Face) |

Configs das vozes (`*.onnx.json`):

- `pt_BR-faber-medium`: espeak `pt-br`, `noise_scale 0.5`, `length_scale 1.0`, `noise_w 0.333`.
- `en_US-lessac-medium`: espeak `en-us`, `noise_scale 0.667`, `length_scale 1.0`, `noise_w 0.8`.

### 3.2 Invocação exata

O texto entra por **stdin**; o WAV sai em `-f`:

```bash
/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/venv/bin/piper \
  -m /home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/voices/pt_BR-faber-medium.onnx \
  -f saida.wav \
  --length-scale 1.0 \
  --sentence-silence 0.25 <<< "Texto narrado em português."
```

- `--length-scale`: velocidade/alongamento. `1.0` normal; `< 1.0` fala mais rápido
  (o projeto institucional usa `0.98` e, no slogan, `0.90`).
- `--sentence-silence`: pausa entre frases, em segundos (padrão usado: `0.25`;
  slogan usa `0`).
- Timeout de segurança: **180 s** por chamada (Node e Python).
- Saída: WAV PCM 22 050 Hz mono. O Remotion consome direto.

Teste verificado nesta máquina (2026-12-02): a frase "Teste de voz local."
gerou 1,45 s de WAV, 22 050 Hz, mono, 64 kB.

### 3.3 Onde o Piper é chamado

**Projeto institucional (Python):**

1. `explainer_video_kix/tools/build_narration.py`
   - Lista `LINES` fixa no próprio script.
   - Gera `public/audio/line-NN.wav`.
   - Mede com o módulo `wave`: `nframes / framerate` (sem ffprobe).
   - Escreve `src/narration.json` com `voice`, `sampleRate` e `lines[]`.

2. `explainer_video_kix/tools_ativacao/build_narration.py`
   - Mesma base, mas com `--length-scale 0.98` e `--sentence-silence 0.15`.
   - Depois do Piper, roda **ffmpeg** para remover silêncio nas pontas:
     `silenceremove` no começo, `areverse`, `silenceremove`, `areverse`.
   - Se o resultado ficar < 0,2 s, usa o WAV bruto.
   - Também gera `tagline.wav` (`length-scale 0.90`, `sentence-silence 0`).
   - Saída em `public/audio-ativacao/` e `src/ativacao/narration.json`.

3. `video_lightning/video/tools/build_narration.py`
   - Suporta `--lang pt|en`.
   - Fonte do texto: `tools/lines.json` (pt) ou `tools/lines.en.json` (en) — os
     arquivos JSON são a **única fonte** do que é falado.
   - O binário PT é o do projeto explainer; o EN usa o mesmo binário com modelo
     `en_US-lessac-medium.onnx`.
   - Saída: `public/audio/` (pt) / `public/audio-en/` (en) + `src/narration.json`
     / `src/narration.en.json`.
   - Permite override por `PIPER_BIN` e `PIPER_MODEL`.

**Projeto Bitcoin Memes (Node):**

`scripts/generate-audio.mjs` implementa o Piper com `child_process.spawn`:

```js
spawn(piperBin, [
  '-m', piperModel,
  '-f', partPath,                 // .part.wav; rename atômico no fim
  '--length-scale', String(lengthScale),
  '--sentence-silence', String(sentenceSilence),
], {stdio: ['pipe', 'ignore', 'pipe']});
// texto vai por child.stdin.end(text)
```

Resolução de caminhos, em ordem de prioridade:

1. `--piper-bin=` / `--piper-model=` na linha de comando;
2. `PIPER_BIN` / `PIPER_MODEL` no ambiente ou `.env`;
3. bloco `tts` da config (`piperBin`/`bin`, `model`);
4. defaults do código, que apontam para o projeto institucional:

```js
const DEFAULT_PIPER_BIN =
  '/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/venv/bin/piper';
const DEFAULT_PIPER_MODEL =
  '/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/voices/pt_BR-faber-medium.onnx';
```

Parâmetros do Piper no Node: `lengthScale` (padrão `1`) e `sentenceSilence`
(padrão `0.25`), validados (devem ser finitos; `lengthScale > 0`). O WAV gerado
também precisa ter ≥ 4096 bytes. O `meta.json` registra `engine: "piper"`,
`voiceId` = nome do modelo (ex.: `pt_BR-faber-medium`), `lengthScale` e
`sentenceSilence`.

### 3.4 Como o projeto institucional sincroniza vídeo e fala

No `video_lightning`, cada bloco dura o que a fala durar:

```
duração do bloco = 0,5 s (lead) + soma das falas + 0,35 s entre falas + 0,8 s (tail)
```

`build_narration.py` mede os WAVs e grava `narration.json`; `scenes.ts` lê esse
JSON e calcula os frames. Mudou o texto → roda o script → os tempos se ajustam.

---

## 4. Como o Remotion consome o áudio

Padrão nos dois projetos: áudio como arquivo estático em `public/`, referenciado
por `staticFile()` dentro de um `<Audio>`, e a composição dura o total do meta.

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

A composição é registrada com `durationInFrames={meta.totalFrames}` e
`fps={meta.fps}`. No projeto institucional o caminho é equivalente, com
`narration.json` e o áudio em `public/audio*`.

Render por script (`scripts/render-video.mjs`) usa:

```
npx remotion render src/index.ts <CompositionId> <output> \
  --codec=h264 --crf=17 --pixel-format=yuv420p --audio-codec=aac \
  --concurrency=2
```

---

## 5. Resumo das chaves e IDs

| Nome | Tipo | Onde | Função |
|---|---|---|---|
| `ELEVENLABS_API_KEY` | **segredo** (`sk_…`, 51 caracteres) | `.env` em `videos_bitcoin_memes` **e** em `videos_blender_hexarcs` (600, gitignored) | autenticar na API ElevenLabs |
| `ELEVENLABS_VOICE_ID` | opcional | ambiente / `.env` | sobrescrever a voz da config |
| `JBFqnCBsd6RMkjVDRZzb` | público | configs e defaults | voz George |
| `eleven_multilingual_v2` | público | `generate-audio.mjs` | modelo TTS do pipeline |
| `eleven_v4` | público | `tts.mjs` | modelo do teste rápido |
| `PIPER_BIN` | caminho, opcional | ambiente / `.env` | binário do Piper |
| `PIPER_MODEL` | caminho, opcional | ambiente / `.env` | modelo `.onnx` do Piper |
| — | — | — | Piper **não usa chave** |

> Regra prática: IDs de voz/modelo podem ser documentados; a API key não.
> O valor real da `ELEVENLABS_API_KEY` permanece só nos arquivos `.env`
> (original e cópia local), nunca no Git nem neste `.md`.

---

## 6. O que foi instalado/portado nesta pasta

Remotion + pipeline de áudio em `/home/zeloko/videos_blender_hexarcs`:

| Arquivo | Conteúdo |
|---|---|
| `package.json` | Remotion **4.0.547**, React **19.3.1**, TypeScript 5.9.3, `@elevenlabs/elevenlabs-js` ^2.81.0 |
| `package-lock.json` | lockfile do `npm install` |
| `tsconfig.json` | ES2022, `jsx: react-jsx`, `strict`, `noEmit` |
| `remotion.config.ts` | JPEG 92, `overwriteOutput`, concorrência 2 |
| `src/index.ts` | `registerRoot(RemotionRoot)` |
| `src/Root.tsx` | composição `HelloRemotion` (1280×720, 30 fps, 150 frames) |
| `src/HelloRemotion.tsx` | composição de teste com spring/fade |
| `scripts/generate-audio.mjs` | pipeline portado: ElevenLabs ou Piper + ffprobe + `meta.json` |
| `.env` | `ELEVENLABS_API_KEY` copiada do projeto Bitcoin Memes (600, gitignored) |
| `.gitignore` | `node_modules/`, `out/`, `.remotion/`, `*.tsbuildinfo` (além de `.env`) |
| `out/hello-remotion.mp4` | render de teste — ignorado pelo git |

Scripts npm:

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

Verificações feitas:

- `npm run typecheck` passa; `remotion compositions` lista
  `HelloRemotion 30 1280x720 150 (5.00 sec)`; o render gerou o MP4.
- Pipeline Piper testado de ponta a ponta com uma config temporária de 2 cenas:
  cena1 3,94 s → 131 frames; cena2 3,46 s → 116 frames; total 307 frames
  (10,233 s, incluindo 60 de outro). Os arquivos de teste foram removidos.
- Chave ElevenLabs validada com `GET https://api.elevenlabs.io/v1/user/subscription`
  → **HTTP 200** (sem gerar áudio, portanto sem gastar créditos).

---

## 7. Como usar o pipeline portado

### 7.1 Config por vídeo

Crie `src/videos/<slug>/video.config.json`:

```json
{
  "id": "MeuVideo",
  "slug": "meu-video",
  "title": "Meu vídeo",
  "width": 1280,
  "height": 720,
  "fps": 30,
  "paddingFrames": 12,
  "outro": {"frames": 60},
  "voice": {"id": "JBFqnCBsd6RMkjVDRZzb", "model": "eleven_multilingual_v2"},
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

### 7.2 Comandos

```bash
cd /home/zeloko/videos_blender_hexarcs

# ElevenLabs (padrão; usa ELEVENLABS_API_KEY do .env)
npm run audio -- meu-video

# Piper local (grátis/offline)
npm run audio:local -- meu-video
# ou
npm run audio -- meu-video --engine=piper

# regerar mesmo que os arquivos já existam
npm run audio -- meu-video --force

# ajustar o ritmo do Piper
npm run audio:local -- meu-video --length-scale=0.95 --sentence-silence=0.2
```

O script:

1. cria `public/videos/<slug>/audio/`;
2. gera cada cena (`.part` + `rename`; mínimo 4096 bytes);
3. mede com `ffprobe`;
4. calcula `durationInFrames = ceil(segundos × fps) + paddingFrames`;
5. grava `src/videos/<slug>/meta.json` com cenas, inícios e total.

Saída típica:

```
▶ Gerando cena1.wav ...
  ✓ cena1.wav (169.5 KB)
  ⏱ 3.94s -> 131 frames @ 30fps (+12)
...
✓ src/videos/meu-video/meta.json atualizado
```

### 7.3 Ligar o áudio na composição Remotion

O `meta.json` gerado aponta para os arquivos em `public/`:

```json
"file": "videos/meu-video/audio/cena1.wav"
```

Na composição, use `staticFile` + `<Audio>` e as durações do meta — o mesmo
padrão da seção 4:

```tsx
<Series.Sequence durationInFrames={scene.durationInFrames}>
  {/* visual */}
  <Audio src={staticFile(scene.file)} />
</Series.Sequence>
```

E registre a composição com `durationInFrames={meta.totalFrames}` e `fps={meta.fps}`.

### 7.4 Piper sem reinstalar

O binário e as vozes continuam nos projetos institucionais e são usados por
caminho absoluto:

```bash
PIPER=/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/venv/bin/piper
VOICE=/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/voices/pt_BR-faber-medium.onnx

echo "Seu texto em português." | "$PIPER" -m "$VOICE" -f out/narracao.wav \
  --length-scale 1.0 --sentence-silence 0.25
```

Para trocar sem editar a config, use `PIPER_BIN`/`PIPER_MODEL` no ambiente ou os
flags `--piper-bin=`/`--piper-model=`.

Se algum dia precisar de uma instalação nova:

```bash
python3 -m venv tools/venv
tools/venv/bin/pip install piper-tts
# baixar o .onnx + .onnx.json de rhasspy/piper-voices (pt_BR/faber/medium)
```

---

## 8. Observações e armadilhas

- **Créditos:** ElevenLabs é pago. O script só regenera o que falta; use
  `--force` apenas quando a narração mudar.
- **Silêncio inicial/final:** o Piper costuma deixar silêncio nas pontas. O
  projeto institucional (ativacao) remove com `ffmpeg silenceremove`; o
  pipeline Node do Bitcoin Memes não remove — o `paddingFrames` compensa.
- **Taxa de amostra:** Piper sai 22 050 Hz; ElevenLabs sai 44 100 Hz. O Remotion
  lida com as duas, mas não assuma uma taxa fixa em processamento externo.
- **Escrita atômica:** ambos usam `.part` + `rename`, e rejeitam arquivos
  < 4096 bytes. Isso evita MP3/WAV truncado entrar no render.
- **`ffprobe` é obrigatório** para o caminho ElevenLabs. Nesta máquina:
  ffmpeg/ffprobe 7.1.5 (Debian 13).
- **Texto é a fonte única:** no institucional, editar o texto e rodar
  `build_narration.py` recalcula todos os tempos; não ajuste frames à mão.
- **Não versione áudio gerado grande nem `.env`.** O `.gitignore` desta pasta já
  cobre `.env`, `output/`, `*.mp4`, `node_modules/` e `out/`.

# Resumo — mini-engine de vídeos

Esta pasta (`/home/zeloko/videos_blender_hexarcs`) é uma **mini-engine de vídeos**:
combina cenas 3D geradas no Blender com composição, legendas e narração no
**Remotion**. O render Blender continua disponível (`./run.sh`), e agora há um
pipeline de áudio (ElevenLabs + Piper) integrado.

## O que está instalado

| Componente | Versão / caminho |
|---|---|
| Remotion | **4.0.547** (React 19.3.1, TypeScript 5.9.3) |
| SDK ElevenLabs | `@elevenlabs/elevenlabs-js` ^2.81.0 |
| Pipeline de áudio | `scripts/generate-audio.mjs` |
| Piper (TTS local) | venv/modelos do projeto institucional, usados por caminho absoluto |
| Chave ElevenLabs | `.env` (permissão 600, ignorado pelo Git) |

Também foi gerado um render de teste em `out/hello-remotion.mp4`.

## Estrutura relevante

```
package.json                 scripts npm (studio, render, audio...)
remotion.config.ts           configuração do render
src/index.ts                 entrada do Remotion
src/Root.tsx                 registro das composições
src/HelloRemotion.tsx        composição de exemplo
scripts/generate-audio.mjs   TTS + ffprobe + meta.json
src/videos/<slug>/           config e meta de cada vídeo
public/videos/<slug>/audio/  áudio servido ao Remotion
.env                         ELEVENLABS_API_KEY (não versionar)
```

## Comandos

```bash
npm run studio                    # Remotion Studio
npm run compositions              # lista composições
npm run render                    # render do exemplo HelloRemotion

npm run audio -- <slug>           # narração ElevenLabs (padrão, pago)
npm run audio:local -- <slug>     # narração Piper (local, grátis)
npm run audio:elevenlabs -- <slug>

npm run typecheck
```

## Como o pipeline de áudio funciona

1. Crie `src/videos/<slug>/video.config.json` com `scenes[].narration` e `fps`.
2. Rode `npm run audio:local -- <slug>` (ou sem `:local` para ElevenLabs).
3. O script gera o áudio em `public/videos/<slug>/audio/`, mede cada arquivo
   com `ffprobe` e grava `src/videos/<slug>/meta.json` com a duração em frames.
4. Na composição Remotion, use `<Audio src={staticFile(scene.file)} />` e
   `durationInFrames` do meta — o vídeo acompanha a fala.

Dois motores disponíveis:

- **ElevenLabs** — MP3, voz George (`JBFqnCBsd6RMkjVDRZzb`), modelo
  `eleven_multilingual_v2`; usa a chave do `.env` e consome créditos.
- **Piper** — WAV 22 050 Hz, offline, sem chave e sem créditos; reutiliza o
  binário e os modelos já existentes nos projetos institucionais.

## Segurança

- A `ELEVENLABS_API_KEY` fica apenas no `.env` (600, fora do Git) e não deve ser
  colada em documentos ou commits.
- Áudios gerados, `node_modules/`, `out/` e o `.env` já estão cobertos pelo
  `.gitignore`.

## Documentação completa

Detalhes de implementação, parâmetros, IDs e comparação com os projetos de
referência: **`PIPELINE_AUDIO_REMOTION.md`**.

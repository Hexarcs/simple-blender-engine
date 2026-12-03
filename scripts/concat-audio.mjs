#!/usr/bin/env node
/**
 * Monta a narração completa de um vídeo na grade de tempo do `meta.json`.
 *
 * Cada cena é preenchida com silêncio até `durationInFrames / fps` segundos
 * (o mesmo intervalo usado pelo Remotion: duração do áudio arredondada para
 * cima + `paddingFrames`). Assim a faixa final tem exatamente
 * `totalFrames / fps` segundos e cada fala cai no frame previsto.
 *
 * Uso:
 *   node scripts/concat-audio.mjs pay-or-die \
 *     projects/Pay_or_die/narracao_completa.mp3
 *
 * Requer ffmpeg no PATH. Funciona com MP3 (ElevenLabs) e WAV (Piper): o áudio
 * é normalizado para 44,1 kHz mono antes do concat.
 */
import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';

const [slug, output] = process.argv.slice(2);
if (!slug || !output) {
	console.error(
		'Uso: node scripts/concat-audio.mjs <slug> <saida.mp3>',
	);
	process.exit(1);
}

const metaPath = resolve('src', 'videos', slug, 'meta.json');
const meta = JSON.parse(readFileSync(metaPath, 'utf8'));
const fps = meta.fps;
const scenes = meta.scenes;

const inputs = [];
const filters = [];
const labels = [];

scenes.forEach((scene, i) => {
	const file = resolve('public', scene.file);
	const target = scene.durationInFrames / fps;
	const t = target.toFixed(6);
	inputs.push('-i', file);
	filters.push(
		`[${i}:a]aresample=44100,aformat=channel_layouts=mono,` +
			`apad=whole_dur=${t},atrim=0:${t},asetpts=PTS-STARTPTS[a${i}]`,
	);
	labels.push(`[a${i}]`);
});

const filterComplex =
	filters.join(';') +
	`;${labels.join('')}concat=n=${scenes.length}:v=0:a=1[out]`;

const args = [
	'-hide_banner',
	'-loglevel',
	'error',
	'-y',
	...inputs,
	'-filter_complex',
	filterComplex,
	'-map',
	'[out]',
	'-c:a',
	'libmp3lame',
	'-q:a',
	'2',
	'-ar',
	'44100',
	output,
];

const result = spawnSync('ffmpeg', args, {stdio: 'inherit'});
if (result.error) {
	console.error(`Falha ao executar ffmpeg: ${result.error.message}`);
	process.exit(1);
}
if (result.status !== 0) {
	process.exit(result.status ?? 1);
}

console.error(
	`✓ ${output} (${scenes.length} cenas, ${(meta.totalFrames / fps).toFixed(3)} s)`,
);

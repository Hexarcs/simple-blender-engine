/**
 * Gera a narração PT-BR de um vídeo, mede o áudio com ffprobe e escreve
 * `src/videos/<slug>/meta.json`.
 *
 * Portado de `/home/zeloko/videos_bitcoin_memes/scripts/generate-audio.mjs`.
 *
 * Dois motores:
 *   - elevenlabs (padrão): API paga, MP3, voz de `voice.id`;
 *   - piper (local/offline): binário Piper, WAV, sem chave e sem créditos.
 *
 * Uso:
 *   node scripts/generate-audio.mjs --video=meu-video
 *   node scripts/generate-audio.mjs meu-video --force
 *   node scripts/generate-audio.mjs meu-video --engine=piper
 *   node scripts/generate-audio.mjs meu-video --engine=piper --length-scale=0.95
 *
 * A fonte do roteiro é `src/videos/<slug>/video.config.json`. O motor pode
 * vir de `--engine=...` ou do bloco `tts` da config:
 *
 *   "tts": {
 *     "engine": "piper",
 *     "piperBin": "/caminho/piper",
 *     "model": "/caminho/voz.onnx",
 *     "lengthScale": 1.0,
 *     "sentenceSilence": 0.25
 *   }
 *
 * Piper: o binário/modelo vêm de `tts`, depois de PIPER_BIN/PIPER_MODEL,
 * depois dos caminhos padrão (projeto institucional, mesma máquina).
 * ElevenLabs: lê ELEVENLABS_API_KEY e ELEVENLABS_VOICE_ID do ambiente ou
 * de `.env`; sem voice id, usa `voice.id` da config ou George.
 */
import {createWriteStream, existsSync} from 'node:fs';
import {mkdir, readFile, rename, rm, stat, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {Readable} from 'node:stream';
import {pipeline} from 'node:stream/promises';
import {execFile, spawn} from 'node:child_process';
import {promisify} from 'node:util';
import {fileURLToPath} from 'node:url';

const execFileAsync = promisify(execFile);
const scriptsDir = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.resolve(scriptsDir, '..');
const DEFAULT_VOICE_ID = 'JBFqnCBsd6RMkjVDRZzb'; // George - storyteller
const DEFAULT_MODEL_ID = 'eleven_multilingual_v2';
const DEFAULT_PIPER_BIN =
	'/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/venv/bin/piper';
const DEFAULT_PIPER_MODEL =
	'/home/zeloko/Videos_institucionais_hexarcs/explainer_video_kix/tools/voices/pt_BR-faber-medium.onnx';

const args = process.argv.slice(2);
const force = args.includes('--force');
const localFlag = args.includes('--local') || args.includes('--piper');
const option = (name, fallback = null) => {
	const flag = args.find((arg) => arg.startsWith(`--${name}=`));
	return flag ? flag.slice(name.length + 3) : fallback;
};
const firstDefined = (...values) =>
	values.find((value) => value !== undefined && value !== null && value !== '');
const videoFlag = args.find((arg) => arg.startsWith('--video='));
const positional = args.find((arg) => !arg.startsWith('-'));
const slug = videoFlag ? videoFlag.slice('--video='.length) : positional;

if (!slug) {
	console.error(
		'Uso: node scripts/generate-audio.mjs <slug> [--engine=piper] [--force]',
	);
	process.exit(1);
}

const configFile = path.join(projectRoot, 'src', 'videos', slug, 'video.config.json');

const loadEnv = async () => {
	const envPath = path.join(projectRoot, '.env');
	try {
		process.loadEnvFile(envPath);
	} catch (err) {
		if (err.code !== 'ENOENT') throw err;
	}
	try {
		// Permite reutilizar o .env da pasta pai, se existir.
		const raw = await readFile(path.resolve(projectRoot, '..', '.env'), 'utf8');
		for (const line of raw.split('\n')) {
			const match = /^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$/.exec(line);
			if (!match) continue;
			const key = match[1];
			let value = match[2].trim();
			if (
				(value.startsWith('"') && value.endsWith('"')) ||
				(value.startsWith("'") && value.endsWith("'"))
			) {
				value = value.slice(1, -1);
			}
			if (process.env[key] === undefined) process.env[key] = value;
		}
	} catch (err) {
		if (err.code !== 'ENOENT') throw err;
	}
};

const probeDuration = async (file) => {
	const {stdout} = await execFileAsync('ffprobe', [
		'-v',
		'error',
		'-show_entries',
		'format=duration',
		'-of',
		'default=noprint_wrappers=1:nokey=1',
		file,
	]);
	const seconds = Number.parseFloat(stdout.trim());
	if (!Number.isFinite(seconds) || seconds <= 0) {
		throw new Error(`ffprobe não conseguiu medir ${file}: ${JSON.stringify(stdout)}`);
	}
	return seconds;
};

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const runPiper = (text, outputPath, opts) =>
	new Promise((resolve, reject) => {
		const child = spawn(
			opts.bin,
			[
				'-m',
				opts.model,
				'-f',
				outputPath,
				'--length-scale',
				String(opts.lengthScale),
				'--sentence-silence',
				String(opts.sentenceSilence),
			],
			{stdio: ['pipe', 'ignore', 'pipe']},
		);
		let stderr = '';
		child.stderr.setEncoding('utf8');
		child.stderr.on('data', (chunk) => {
			stderr += chunk;
			if (stderr.length > 4000) stderr = stderr.slice(-4000);
		});
		const timer = setTimeout(() => {
			child.kill('SIGKILL');
			reject(new Error('Piper excedeu 180s'));
		}, 180_000);
		child.on('error', (err) => {
			clearTimeout(timer);
			reject(err);
		});
		child.on('close', (code) => {
			clearTimeout(timer);
			if (code === 0) {
				resolve();
			} else {
				reject(
					new Error(
						`Piper falhou (código ${code}): ${stderr.trim() || 'sem stderr'}`,
					),
				);
			}
		});
		child.stdin.end(text);
	});

const main = async () => {
	await loadEnv();

	let config;
	try {
		const raw = await readFile(configFile, 'utf8');
		config = JSON.parse(raw);
	} catch (err) {
		throw new Error(`Não consegui ler ${path.relative(projectRoot, configFile)}: ${err.message}`);
	}

	if (!Array.isArray(config.scenes) || config.scenes.length === 0) {
		throw new Error(`A config de ${slug} não tem cenas.`);
	}

	const fps = config.fps ?? 30;
	const paddingFrames = config.paddingFrames ?? 12;
	const outroFrames = config.outro?.frames ?? 0;

	const tts = config.tts ?? {};
	const requestedEngine = (
		option('engine') ??
		(localFlag ? 'piper' : null) ??
		tts.engine ??
		'elevenlabs'
	)
		.toString()
		.toLowerCase();
	const engine = requestedEngine === 'local' ? 'piper' : requestedEngine;
	if (!['elevenlabs', 'piper'].includes(engine)) {
		throw new Error(
			`Motor de áudio desconhecido: ${requestedEngine}. Use elevenlabs ou piper (--engine=...).`,
		);
	}

	const modelId = engine === 'elevenlabs' ? config.voice?.model ?? DEFAULT_MODEL_ID : 'piper';
	const voiceId =
		engine === 'elevenlabs'
			? process.env.ELEVENLABS_VOICE_ID?.trim() ||
				config.voice?.id ||
				DEFAULT_VOICE_ID
			: '';

	const piperBin =
		engine === 'piper'
			? firstDefined(
					option('piper-bin'),
					process.env.PIPER_BIN,
					tts.piperBin,
					tts.bin,
					DEFAULT_PIPER_BIN,
				)
			: null;
	const piperModel =
		engine === 'piper'
			? firstDefined(
					option('piper-model'),
					process.env.PIPER_MODEL,
					tts.model,
					DEFAULT_PIPER_MODEL,
				)
			: null;
	const piperVoice = piperModel
		? path.basename(piperModel).replace(/\.onnx$/i, '')
		: '';
	const lengthScale =
		engine === 'piper'
			? Number(firstDefined(option('length-scale'), tts.lengthScale, 1))
			: 1;
	const sentenceSilence =
		engine === 'piper'
			? Number(firstDefined(option('sentence-silence'), tts.sentenceSilence, 0.25))
			: 0;

	if (engine === 'piper') {
		if (!Number.isFinite(lengthScale) || lengthScale <= 0) {
			throw new Error(`lengthScale inválido: ${lengthScale}`);
		}
		if (!Number.isFinite(sentenceSilence) || sentenceSilence < 0) {
			throw new Error(`sentenceSilence inválido: ${sentenceSilence}`);
		}
		if (!existsSync(piperBin)) {
			throw new Error(
				`Piper não encontrado: ${piperBin}. Defina PIPER_BIN ou tts.piperBin na config.`,
			);
		}
		if (!existsSync(piperModel)) {
			throw new Error(
				`Modelo Piper não encontrado: ${piperModel}. Defina PIPER_MODEL ou tts.model na config.`,
			);
		}
	}

	const audioRel = (config.audioDir ?? `videos/${slug}/audio`).replace(
		/^\/+|\/+$/g,
		'');
	const audioDir = path.join(projectRoot, 'public', audioRel);
	const metaFile = config.metaFile
		? path.join(projectRoot, config.metaFile)
		: path.join(projectRoot, 'src', 'videos', slug, 'meta.json');
	const metaDir = path.dirname(metaFile);

	await mkdir(audioDir, {recursive: true});
	await mkdir(metaDir, {recursive: true});

	console.log(`Vídeo: ${config.title ?? slug} (${slug})`);
	if (engine === 'piper') {
		console.log(`Motor: Piper local | voz: ${piperVoice} | ${fps} fps`);
	} else {
		console.log(`Motor: ElevenLabs | voz: ${voiceId} | modelo: ${modelId} | ${fps} fps`);
	}

	let clientPromise;
	const getClient = async () => {
		if (clientPromise) return clientPromise;
		const apiKey = process.env.ELEVENLABS_API_KEY;
		if (!apiKey) {
			throw new Error('ELEVENLABS_API_KEY não encontrada no ambiente nem em .env');
		}
		clientPromise = import('@elevenlabs/elevenlabs-js').then(
			({ElevenLabsClient}) => new ElevenLabsClient({apiKey}),
		);
		return clientPromise;
	};

	const results = [];

	for (const scene of config.scenes) {
		if (!scene.id) {
			throw new Error('Toda cena da config precisa de um id.');
		}
		if (!scene.narration || !scene.narration.trim()) {
			throw new Error(`A cena ${scene.id} não tem narração.`);
		}

		const extension = engine === 'piper' ? 'wav' : 'mp3';
		const fileName = `${scene.id}.${extension}`;
		const outputPath = path.join(audioDir, fileName);
		const partPath = path.join(audioDir, `${scene.id}.part.${extension}`);
		// Voz/modelo por cena (opcional); sem override, usa o global da config.
		const sceneVoiceId =
			engine === 'elevenlabs'
				? scene.voiceId?.trim() || scene.voice?.id?.trim() || voiceId
				: '';
		const sceneModelId =
			engine === 'elevenlabs'
				? scene.modelId?.trim() || modelId
				: modelId;

		let shouldGenerate = force;
		if (!shouldGenerate) {
			try {
				const info = await stat(outputPath);
				shouldGenerate = info.size < 4096;
			} catch {
				shouldGenerate = true;
			}
		}

		if (shouldGenerate) {
			console.log(`\n▶ Gerando ${fileName} ...`);
			if (engine === 'piper') {
				try {
					await runPiper(scene.narration, partPath, {
						bin: piperBin,
						model: piperModel,
						lengthScale,
						sentenceSilence,
					});
					const info = await stat(partPath);
					if (info.size < 4096) {
						throw new Error(`arquivo gerado suspeito (${info.size} bytes)`);
					}
					await rename(partPath, outputPath);
					console.log(`  ✓ ${fileName} (${(info.size / 1024).toFixed(1)} KB)`);
				} catch (err) {
					await rm(partPath, {force: true});
					throw err;
				}
			} else {
				const client = await getClient();
				console.log(`  voz: ${sceneVoiceId}`);
				let lastError;
				for (let attempt = 1; attempt <= 4; attempt++) {
					try {
						const audio = await client.textToSpeech.convert(sceneVoiceId, {
							text: scene.narration,
							modelId: sceneModelId,
							outputFormat: 'mp3_44100_128',
							voiceSettings: {
								stability: 0.45,
								similarityBoost: 0.8,
								style: 0.12,
								useSpeakerBoost: true,
								speed: 1.0,
							},
						});
						await pipeline(Readable.fromWeb(audio), createWriteStream(partPath));
						const info = await stat(partPath);
						if (info.size < 4096) {
							throw new Error(`arquivo gerado suspeito (${info.size} bytes)`);
						}
						await rename(partPath, outputPath);
						console.log(`  ✓ ${fileName} (${(info.size / 1024).toFixed(1)} KB)`);
						lastError = undefined;
						break;
					} catch (err) {
						lastError = err;
						await rm(partPath, {force: true});
						const status = err?.statusCode ?? err?.status ?? '?';
						console.error(
							`  tentativa ${attempt}/4 falhou (status ${status}): ${err.message}`,
						);
						if (attempt < 4) await sleep(1500 * attempt);
					}
				}
				if (lastError) throw lastError;
			}
		} else {
			console.log(`\n✓ ${fileName} já existe, mantendo.`);
		}

		const seconds = await probeDuration(outputPath);
		const durationInFrames = Math.ceil(seconds * fps) + paddingFrames;
		results.push({
			id: scene.id,
			...(scene.speaker ? {speaker: scene.speaker} : {}),
			file: `${audioRel}/${fileName}`,
			durationSeconds: Number(seconds.toFixed(3)),
			durationInFrames,
			...(engine === 'elevenlabs' ? {voiceId: sceneVoiceId} : {}),
		});
		console.log(
			`  ⏱ ${seconds.toFixed(2)}s -> ${durationInFrames} frames @ ${fps}fps (+${paddingFrames})`,
		);
	}

	let cursor = 0;
	for (const scene of results) {
		scene.startFrame = cursor;
		scene.startSeconds = Number((cursor / fps).toFixed(3));
		cursor += scene.durationInFrames;
	}
	const narrationFrames = cursor;
	const totalFrames = narrationFrames + outroFrames;

	const meta = {
		schemaVersion: 2,
		slug,
		title: config.title ?? slug,
		fps,
		paddingFrames,
		outroFrames,
		engine,
		modelId,
		voiceId: engine === 'piper' ? piperVoice : voiceId,
		...(engine === 'elevenlabs'
			? {voices: [...new Set(results.map((scene) => scene.voiceId).filter(Boolean))]}
			: {}),
		...(engine === 'piper' ? {lengthScale, sentenceSilence} : {}),
		generatedAt: new Date().toISOString(),
		narrationFrames,
		totalFrames,
		totalSeconds: Number((totalFrames / fps).toFixed(3)),
		scenes: results,
	};

	await writeFile(metaFile, `${JSON.stringify(meta, null, 2)}\n`, 'utf8');

	console.log('\nResumo:');
	for (const scene of results) {
		console.log(
			`  ${scene.id}: ${scene.durationSeconds}s -> ${scene.durationInFrames}f (início ${scene.startFrame})`,
		);
	}
	console.log(
		`  narração: ${narrationFrames}f | outro: ${outroFrames}f | total: ${totalFrames}f (${meta.totalSeconds}s)`,
	);
	console.log(`\n✓ ${path.relative(projectRoot, metaFile)} atualizado`);
};

main().catch((err) => {
	console.error('\nFALHOU:', err);
	process.exit(1);
});

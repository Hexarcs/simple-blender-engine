import {
	AbsoluteFill,
	Audio,
	Img,
	OffthreadVideo,
	Sequence,
	interpolate,
	staticFile,
	spring,
	useCurrentFrame,
	useVideoConfig,
} from 'remotion';
import {loadFont} from '@remotion/google-fonts/Fraunces';
import {loadFont as loadManrope} from '@remotion/google-fonts/Manrope';
import metaJson from './videos/cofre-fendido/meta.json';
import configJson from './videos/cofre-fendido/video.config.json';

const fraunces = loadFont('normal', {weights: ['600', '700'], subsets: ['latin']});
const manrope = loadFont('normal', {
	weights: ['400', '500', '700'],
	subsets: ['latin'],
});

const FONT_SERIF = fraunces.fontFamily;
const FONT_SANS = manrope.fontFamily;

const GOLD = '#E3BE7A';
const GOLD_SOFT = '#D9B36A';
const CREAM = '#F5EFE2';
const INK = '#0A0806';

type SceneTiming = {
	id: string;
	speaker: string;
	file: string;
	startFrame: number;
	durationInFrames: number;
};

type ConfigScene = {
	id: string;
	speaker: string;
	narration: string;
};

const metaScenes = metaJson.scenes as SceneTiming[];
const configScenes = configJson.scenes as ConfigScene[];

const scenes = metaScenes.map((ms) => {
	const cs = configScenes.find((c) => c.id === ms.id);
	return {...ms, narration: cs?.narration ?? ''};
});

// Elementos gráficos de fábula — aparecem em cenas pontuais e somem.
const GRAPHICS: Record<string, string> = {
	c1_s1_abertura: 'O REI COME PRIMEIRO',
	c1_s3_corte: 'MEIA MOEDA AO ARTESÃO',
	c2_s2_cobranca: 'COBRADO NA FONTE',
	c3_s1_luxo: 'O BANQUETE DO REI, A CONTA DO ARTESÃO',
	c4_s2_pagamento: '₿ O VALOR CHEGA INTEIRO',
};

const VIDEO_FRAMES = 2217;
const OUTRO_FRAMES = 48;
const TOTAL_FRAMES = VIDEO_FRAMES + OUTRO_FRAMES;

const Ornament = ({width = 220}: {width?: number}) => (
	<div
		style={{
			display: 'flex',
			alignItems: 'center',
			gap: 10,
			opacity: 0.9,
		}}
	>
		<div
			style={{
				height: 1,
				width,
				background: `linear-gradient(90deg, transparent, ${GOLD})`,
			}}
		/>
		<svg width="9" height="9" viewBox="0 0 10 10">
			<polygon points="5,0 10,5 5,10 0,5" fill={GOLD} />
		</svg>
		<div
			style={{
				height: 1,
				width,
				background: `linear-gradient(270deg, transparent, ${GOLD})`,
			}}
		/>
	</div>
);

const GraphicCaption = ({
	label,
	duration,
}: {
	label: string;
	duration: number;
}) => {
	const frame = useCurrentFrame();
	const appear = spring({
		frame,
		fps: 24,
		config: {damping: 18, stiffness: 90, mass: 0.8},
	});
	const opacity = interpolate(
		frame,
		[0, 10, duration * 0.7, duration - 12],
		[0, 1, 1, 0],
		{extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
	);

	return (
		<AbsoluteFill
			style={{
				alignItems: 'center',
				justifyContent: 'flex-start',
				paddingTop: 300,
				opacity,
			}}
		>
			<div
				style={{
					display: 'flex',
					flexDirection: 'column',
					alignItems: 'center',
					gap: 14,
					transform: `translateY(${(1 - appear) * 18}px)`,
				}}
			>
				<Ornament width={120} />
				<div
					style={{
						fontFamily: FONT_SERIF,
						fontWeight: 600,
						fontSize: 44,
						letterSpacing: '0.14em',
						color: GOLD,
						textAlign: 'center',
						padding: '0 70px',
						textShadow: '0 2px 24px rgba(0,0,0,0.75)',
					}}
				>
					{label}
				</div>
				<Ornament width={120} />
			</div>
		</AbsoluteFill>
	);
};

const Subtitle = ({text, duration}: {text: string; duration: number}) => {
	const frame = useCurrentFrame();
	const opacity = interpolate(
		frame,
		[0, 6, duration - 8, duration],
		[0, 1, 1, 0],
		{extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
	);
	const rise = interpolate(frame, [0, 6], [12, 0], {
		extrapolateRight: 'clamp',
	});

	return (
		<AbsoluteFill
			style={{
				alignItems: 'center',
				justifyContent: 'flex-end',
				paddingBottom: 150,
				opacity,
			}}
		>
			<div
				style={{
					display: 'flex',
					alignItems: 'center',
					maxWidth: 900,
					margin: '0 40px',
					background: 'rgba(10,8,6,0.62)',
					borderLeft: `3px solid ${GOLD_SOFT}`,
					borderRadius: 14,
					padding: '22px 30px',
					transform: `translateY(${rise}px)`,
				}}
			>
				<div
					style={{
						fontFamily: FONT_SANS,
						fontWeight: 500,
						fontSize: 38,
						lineHeight: 1.32,
						color: CREAM,
						textAlign: 'left',
						textShadow: '0 1px 8px rgba(0,0,0,0.6)',
					}}
				>
					{text}
				</div>
			</div>
		</AbsoluteFill>
	);
};

const Outro = () => {
	const frame = useCurrentFrame();
	const appear = spring({
		frame,
		fps: 24,
		config: {damping: 16, stiffness: 80, mass: 0.9},
	});
	const fade = interpolate(frame, [0, 12], [0, 1], {
		extrapolateRight: 'clamp',
	});

	return (
		<AbsoluteFill
			style={{
				background:
					'radial-gradient(circle at 50% 42%, #2A2116 0%, #171009 45%, #0A0806 100%)',
				alignItems: 'center',
				justifyContent: 'center',
				opacity: fade,
			}}
		>
			<div
				style={{
					display: 'flex',
					flexDirection: 'column',
					alignItems: 'center',
					gap: 40,
					transform: `scale(${0.82 + appear * 0.18})`,
				}}
			>
				<Img
					src={staticFile('videos/cofre-fendido/logo.png')}
					style={{width: 300, height: 300, objectFit: 'contain'}}
				/>
				<Ornament width={150} />
				<div
					style={{
						fontFamily: FONT_SERIF,
						fontWeight: 600,
						fontSize: 58,
						letterSpacing: '0.04em',
						color: CREAM,
						textAlign: 'center',
						padding: '0 60px',
					}}
				>
					O suor é seu.
					<br />
					<span style={{color: GOLD}}>O valor também.</span>
				</div>
				<Ornament width={150} />
			</div>
		</AbsoluteFill>
	);
};

export const CofreFendido = () => {
	return (
		<AbsoluteFill style={{backgroundColor: INK}}>
			<Sequence from={0} durationInFrames={VIDEO_FRAMES}>
				<OffthreadVideo src={staticFile('videos/cofre-fendido/base.mp4')} />
			</Sequence>

			{scenes.map((scene) => (
				<Sequence
					key={scene.id}
					from={scene.startFrame}
					durationInFrames={scene.durationInFrames}
				>
					<Subtitle text={scene.narration} duration={scene.durationInFrames} />
					{GRAPHICS[scene.id] ? (
						<GraphicCaption
							label={GRAPHICS[scene.id]}
							duration={scene.durationInFrames}
						/>
					) : null}
				</Sequence>
			))}

			<Sequence from={VIDEO_FRAMES} durationInFrames={OUTRO_FRAMES}>
				<Outro />
			</Sequence>

			<Sequence from={0} durationInFrames={VIDEO_FRAMES}>
				<Audio src={staticFile('videos/cofre-fendido/narracao.mp3')} />
			</Sequence>
		</AbsoluteFill>
	);
};

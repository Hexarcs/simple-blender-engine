import {
	AbsoluteFill,
	interpolate,
	spring,
	useCurrentFrame,
	useVideoConfig,
} from 'remotion';

export const HelloRemotion = () => {
	const frame = useCurrentFrame();
	const {fps, durationInFrames} = useVideoConfig();

	const entry = spring({frame, fps, config: {damping: 200}});
	const opacity = interpolate(frame, [0, 20], [0, 1], {
		extrapolateRight: 'clamp',
	});
	const exit = interpolate(
		frame,
		[durationInFrames - 25, durationInFrames],
		[1, 0],
		{extrapolateLeft: 'clamp'},
	);

	return (
		<AbsoluteFill
			style={{
				backgroundColor: '#05060a',
				justifyContent: 'center',
				alignItems: 'center',
				fontFamily: 'system-ui, sans-serif',
				color: '#f5f5f5',
			}}
		>
			<div
				style={{
					opacity: opacity * exit,
					transform: `scale(${0.8 + entry * 0.2})`,
					textAlign: 'center',
				}}
			>
				<div style={{fontSize: 72, fontWeight: 700}}>Remotion</div>
				<div style={{fontSize: 28, opacity: 0.7, marginTop: 16}}>
					instalado em videos_blender_hexarcs
				</div>
			</div>
		</AbsoluteFill>
	);
};

import {Composition} from 'remotion';
import {HelloRemotion} from './HelloRemotion';
import {CofreFendido} from './CofreFendido';

export const RemotionRoot = () => {
	return (
		<>
			<Composition
				id="HelloRemotion"
				component={HelloRemotion}
				durationInFrames={150}
				fps={30}
				width={1280}
				height={720}
			/>
			<Composition
				id="CofreFendido"
				component={CofreFendido}
				durationInFrames={2265}
				fps={24}
				width={1080}
				height={1920}
			/>
		</>
	);
};

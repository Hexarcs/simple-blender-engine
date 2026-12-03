import {Composition} from 'remotion';
import {HelloRemotion} from './HelloRemotion';

export const RemotionRoot = () => {
	return (
		<Composition
			id="HelloRemotion"
			component={HelloRemotion}
			durationInFrames={150}
			fps={30}
			width={1280}
			height={720}
		/>
	);
};

import React from 'react';
import {CalculateMetadataFunction, Composition, staticFile} from 'remotion';
import {Doc, DocProps} from './Doc';

// One composition for every documentary. Pass --props='{"slug":"my-topic"}' to pick the project.
const withTimeline: CalculateMetadataFunction<DocProps> = async ({props}) => {
	const tl = await fetch(staticFile(`${props.slug}/tl.json`)).then((r) => r.json());
	return {durationInFrames: Math.round(tl.total * 30), props: {...props, tl}};
};

export const Root: React.FC = () => (
	<Composition id="Doc" component={Doc} durationInFrames={300} fps={30} width={1920} height={1080}
		defaultProps={{slug: 'example', tl: null} as DocProps} calculateMetadata={withTimeline} />
);

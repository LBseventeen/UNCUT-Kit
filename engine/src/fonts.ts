// Fonts a style.json can name. Add a line here to offer another Google font.
import {loadFont as inter} from '@remotion/google-fonts/Inter';
import {loadFont as montserrat} from '@remotion/google-fonts/Montserrat';
import {loadFont as oswald} from '@remotion/google-fonts/Oswald';
import {loadFont as bebas} from '@remotion/google-fonts/BebasNeue';
import {loadFont as playfair} from '@remotion/google-fonts/PlayfairDisplay';
import {loadFont as spaceGrotesk} from '@remotion/google-fonts/SpaceGrotesk';
import {loadFont as jetbrains} from '@remotion/google-fonts/JetBrainsMono';
import {loadFont as plexMono} from '@remotion/google-fonts/IBMPlexMono';
import {loadFont as spaceMono} from '@remotion/google-fonts/SpaceMono';

const SANS: Record<string, () => string> = {
	Inter: () => inter('normal', {weights: ['300', '500', '600', '700', '800'], subsets: ['latin']}).fontFamily,
	Montserrat: () => montserrat('normal', {weights: ['300', '500', '600', '700', '800'], subsets: ['latin']}).fontFamily,
	Oswald: () => oswald('normal', {weights: ['300', '500', '600', '700'], subsets: ['latin']}).fontFamily,
	'Bebas Neue': () => bebas('normal', {weights: ['400'], subsets: ['latin']}).fontFamily,
	'Playfair Display': () => playfair('normal', {weights: ['500', '600', '700', '800'], subsets: ['latin']}).fontFamily,
	'Space Grotesk': () => spaceGrotesk('normal', {weights: ['300', '500', '600', '700'], subsets: ['latin']}).fontFamily,
};
const MONO: Record<string, () => string> = {
	'JetBrains Mono': () => jetbrains('normal', {weights: ['400', '500'], subsets: ['latin']}).fontFamily,
	'IBM Plex Mono': () => plexMono('normal', {weights: ['400', '500'], subsets: ['latin']}).fontFamily,
	'Space Mono': () => spaceMono('normal', {weights: ['400', '700'], subsets: ['latin']}).fontFamily,
};
const cache: Record<string, string> = {};
export const sansFont = (name?: string) => (cache['s' + name] ??= (SANS[name || 'Inter'] || SANS.Inter)());
export const monoFont = (name?: string) => (cache['m' + name] ??= (MONO[name || 'JetBrains Mono'] || MONO['JetBrains Mono'])());

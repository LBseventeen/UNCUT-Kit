import React from 'react';
import {Video as MVideo} from '@remotion/media';
import {AbsoluteFill, Audio, Easing, Sequence, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {monoFont, sansFont} from './fonts';

/*
 * DocStyleKit renderer. Everything visual is driven by <slug>/tl.json, which pipeline/build.py writes.
 * Colours, fonts and channel name come from style.json (copied into tl.style by build.py).
 * Shot kinds: clip, split, brand, stat, tri, chapter, quote, title.
 * Transitions: fade, dissolve, push, blur, light, drop, cut.
 */

const FPS = 30;
type Pal = {ink: string; navy: string; accent: string; glow: string; silver: string; white: string; tint: string};
const DEFAULT_P: Pal = {ink: '#04060c', navy: '#0a1330', accent: '#3d5cff', glow: '#9cdcff', silver: '#b9c2d8', white: '#f4f6fc', tint: '#1b2c80'};
// Set once per render from tl.style (one composition renders per process, so module state is safe)
let P: Pal = DEFAULT_P;
let sans = 'sans-serif';
let mono = 'monospace';
let CH = {channel: 'YOUR CHANNEL', tagline: 'A DOCUMENTARY'};

const cl = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const eOut = Easing.bezier(0.16, 1, 0.3, 1);
const eIO = Easing.bezier(0.65, 0, 0.35, 1);
export type Shot = {s: number; e: number; kind: string; tr: string; clip: string; pre?: number; [k: string]: any};
export type TL = {total: number; shots: Shot[]; subs: {s: number; e: number; words: {w: string; s: number; e: number}[]}[]; style?: any};
export type DocProps = {slug: string; tl: TL | null};
const useT = () => { const f = useCurrentFrame(); return {f, t: f / FPS}; };
const ease = (t: number, a: number, b: number) => interpolate(t, [a, b], [0, 1], {...cl, easing: eOut});
const hexA = (hex: string, a: number) => hex + Math.round(a * 255).toString(16).padStart(2, '0');

/* ---------------- transitions */
const Enter: React.FC<{tr: string; pre: number; children: React.ReactNode}> = ({tr, pre, children}) => {
	const {f} = useT();
	const ov = Math.max(1, Math.round(pre * FPS));
	let style: React.CSSProperties = {}; let over: React.ReactNode = null;
	const p = interpolate(f, [0, ov], [0, 1], {...cl, easing: eIO});
	if (tr === 'dissolve') style = {opacity: p};
	else if (tr === 'push') style = {opacity: p, transform: `scale(${1.06 - 0.06 * p})`};
	else if (tr === 'blur') style = {opacity: p, filter: `blur(${(1 - p) * 16}px)`};
	else if (tr === 'fade') style = {opacity: interpolate(f, [0, 14], [0, 1], {...cl, easing: eIO})};
	else if (tr === 'light' || tr === 'drop') {
		const L = tr === 'drop' ? 16 : 22;
		const q = interpolate(f, [0, L], [0, 1], cl);
		over = <AbsoluteFill style={{mixBlendMode: 'screen', opacity: interpolate(f, [0, 3, L], [0, tr === 'drop' ? 0.9 : 0.7, 0], cl),
			background: `radial-gradient(ellipse 60% 90% at ${-20 + q * 140}% 50%, ${P.glow} 0%, ${P.accent} 35%, transparent 70%)`}} />;
		if (tr === 'drop') style = {transform: `scale(${interpolate(f, [0, 10], [1.08, 1], {...cl, easing: eOut})})`};
	}
	return <AbsoluteFill><AbsoluteFill style={style}>{children}</AbsoluteFill>{over}</AbsoluteFill>;
};

/* ---------------- graded background clip (stills arrive as clips too; the slow push-in is the Ken Burns) */
const Bg: React.FC<{sh: Shot; src?: string; dim?: number; blur?: number; archive?: boolean; pos?: string}> = ({sh, src, dim = 0, blur = 0, archive, pos = '50% 50%'}) => {
	const {t} = useT(); const d = sh.e - sh.s + (sh.pre || 0);
	const z = interpolate(t, [0, d], sh.zoomOut ? [1.1, 1.02] : [1.02, 1.08]);
	const grade = archive ? 'grayscale(0.75) contrast(1.15) brightness(0.9)' : 'saturate(0.92) contrast(1.06)';
	return (
		<AbsoluteFill style={{overflow: 'hidden', background: P.ink}}>
			<AbsoluteFill style={{transform: `scale(${z})`, filter: `${grade} blur(${blur}px) brightness(${1 - dim})`}}>
				<MVideo src={staticFile(src || sh.clip)} muted objectFit="cover" style={{width: '100%', height: '100%', objectPosition: pos}} />
			</AbsoluteFill>
			<AbsoluteFill style={{background: `linear-gradient(180deg, ${hexA(P.navy, 0.2)} 0%, transparent 30%, transparent 62%, ${hexA(P.ink, 0.8)} 100%)`}} />
			<AbsoluteFill style={{background: P.tint, mixBlendMode: 'soft-light', opacity: archive ? 0.5 : 0.28}} />
			<AbsoluteFill style={{background: 'radial-gradient(ellipse at center, transparent 50%, rgba(2,4,10,0.6) 100%)'}} />
		</AbsoluteFill>
	);
};

/* ---------------- lower third */
const LowerThird: React.FC<{k?: string; title: string; sub?: string; at?: number}> = ({k, title, sub, at = 0.5}) => {
	const {t} = useT();
	const a = ease(t, at, at + 0.7); const b = ease(t, at + 0.25, at + 0.95); const c = ease(t, at + 0.45, at + 1.15);
	return (
		<div style={{position: 'absolute', left: 110, bottom: 190}}>
			{k && <div style={{fontFamily: mono, fontSize: 22, letterSpacing: 6, color: P.glow, opacity: b, transform: `translateY(${(1 - b) * 10}px)`}}>{k}</div>}
			<div style={{height: 3, width: 520 * a, background: `linear-gradient(90deg, ${P.accent}, ${hexA(P.glow, 0)})`, margin: '12px 0 14px'}} />
			<div style={{overflow: 'hidden'}}>
				<div style={{fontFamily: sans, fontWeight: 700, fontSize: 58, color: P.white, letterSpacing: -0.5, lineHeight: 1.05, transform: `translateY(${(1 - b) * 100}%)`, textShadow: '0 2px 20px rgba(0,0,0,0.6)'}}>{title}</div>
			</div>
			{sub && <div style={{fontFamily: sans, fontWeight: 500, fontSize: 28, color: P.silver, marginTop: 10, opacity: c, textShadow: '0 2px 14px rgba(0,0,0,0.7)'}}>{sub}</div>}
		</div>
	);
};

/* ---------------- source / data card (top-right glass panel) */
const Card: React.FC<{k: string; title: string; meta: string[]; at?: number; icon?: string}> = ({k, title, meta, at = 0.7, icon = 'play'}) => {
	const {t} = useT();
	const a = ease(t, at, at + 0.6);
	return (
		<div style={{position: 'absolute', right: 96, top: 90, width: 520, padding: '24px 28px', borderRadius: 14, background: hexA(P.ink, 0.62), backdropFilter: 'blur(18px)',
			border: `1px solid ${hexA(P.glow, 0.22)}`, boxShadow: '0 20px 60px rgba(0,0,0,0.45)', opacity: a, transform: `translateX(${(1 - a) * 40}px)`}}>
			<div style={{display: 'flex', alignItems: 'center', gap: 12}}>
				{icon === 'play'
					? <svg width="34" height="24" viewBox="0 0 34 24"><rect width="34" height="24" rx="6" fill={P.accent} /><path d="M13 7l9 5-9 5z" fill="#fff" /></svg>
					: <svg width="26" height="26" viewBox="0 0 26 26"><rect x="3" y="2" width="20" height="22" rx="3" fill={P.accent} /><rect x="7" y="8" width="12" height="2" fill="#fff" /><rect x="7" y="13" width="12" height="2" fill="#fff" /><rect x="7" y="18" width="8" height="2" fill="#fff" /></svg>}
				<span style={{fontFamily: mono, fontSize: 18, letterSpacing: 4, color: P.glow}}>{k}</span>
			</div>
			<div style={{fontFamily: sans, fontWeight: 700, fontSize: 36, color: P.white, marginTop: 14, lineHeight: 1.15}}>{title}</div>
			<div style={{height: 1, background: hexA(P.silver, 0.25), margin: '16px 0 12px'}} />
			{meta.map((m, i) => {
				const r = ease(t, at + 0.3 + i * 0.18, at + 0.8 + i * 0.18);
				return <div key={i} style={{fontFamily: mono, fontSize: 21, color: P.silver, lineHeight: 1.7, whiteSpace: 'pre', opacity: r, transform: `translateX(${(1 - r) * 14}px)`}}>{m}</div>;
			})}
		</div>
	);
};

const Clip: React.FC<{sh: Shot}> = ({sh}) => {
	const {f, t} = useT();
	return (
		<AbsoluteFill>
			<Bg sh={sh} archive={!!sh.archive} pos={sh.pos} />
			{sh.archive && <>
				<AbsoluteFill style={{opacity: 0.1, background: `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='n'><feTurbulence baseFrequency='0.75' seed='${f % 7}'/></filter><rect width='300' height='300' filter='url(%23n)'/></svg>")`, mixBlendMode: 'overlay'}} />
				<div style={{position: 'absolute', left: 110, top: 92, display: 'flex', alignItems: 'center', gap: 14, fontFamily: mono, fontSize: 24, letterSpacing: 5, color: P.white, opacity: ease(t, 0.1, 0.5)}}>
					<span style={{width: 12, height: 12, borderRadius: 6, background: P.glow, opacity: f % 30 < 18 ? 1 : 0.2}} />{sh.archive}
				</div>
			</>}
			{sh.date && <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', background: hexA(P.ink, 0.53)}}>
				<div style={{fontFamily: mono, fontSize: 24, letterSpacing: 12, color: P.glow, opacity: ease(t, 0.2, 0.7)}}>{sh.date.k}</div>
				<div style={{fontFamily: sans, fontWeight: 300, fontSize: 150, color: P.white, letterSpacing: 4, marginTop: 10, opacity: ease(t, 0.35, 1.0), filter: `blur(${(1 - ease(t, 0.35, 1.0)) * 12}px)`}}>{sh.date.d}</div>
				<div style={{width: 700 * ease(t, 0.6, 1.3), height: 2, background: `linear-gradient(90deg, transparent, ${P.accent}, transparent)`, marginTop: 16}} />
			</AbsoluteFill>}
			{sh.lt && <LowerThird {...sh.lt} />}
			{sh.card && <Card {...sh.card} />}
			{sh.feat && <div style={{position: 'absolute', left: 110, top: 92, display: 'flex', alignItems: 'center', gap: 12, fontFamily: mono, fontSize: 20, letterSpacing: 5, color: P.white, opacity: ease(t, 0.1, 0.5),
				padding: '8px 16px', borderRadius: 8, background: hexA(P.ink, 0.55), border: `1px solid ${hexA(P.glow, 0.25)}`}}><span style={{width: 10, height: 10, borderRadius: 5, background: P.glow, opacity: f % 30 < 18 ? 1 : 0.25}} />{sh.feat}</div>}
		</AbsoluteFill>
	);
};

/* ---------------- split: framed clip + explainer panel */
const Split: React.FC<{sh: Shot}> = ({sh}) => {
	const {t} = useT();
	const a = ease(t, 0.05, 0.8);
	const pn = sh.panel;
	return (
		<AbsoluteFill>
			<Bg sh={sh} dim={0.55} blur={24} archive={!!sh.archive} />
			<AbsoluteFill style={{background: `linear-gradient(90deg, transparent 40%, ${hexA(P.ink, 0.87)} 100%)`}} />
			<div style={{position: 'absolute', left: 96, top: 170, width: 1040, height: 585, borderRadius: 16, overflow: 'hidden', border: `1px solid ${hexA(P.glow, 0.25)}`,
				boxShadow: '0 30px 80px rgba(0,0,0,0.6)', transform: `translateX(${(1 - a) * -60}px) scale(${0.96 + 0.04 * a})`, opacity: a}}>
				<Bg sh={sh} pos={sh.pos} archive={!!sh.archive} />
			</div>
			<div style={{position: 'absolute', left: 1200, top: 190, width: 620}}>
				<div style={{fontFamily: mono, fontSize: 22, letterSpacing: 6, color: P.glow, opacity: ease(t, 0.3, 0.8)}}>{pn.k}</div>
				<div style={{fontFamily: sans, fontWeight: 800, fontSize: 64, color: P.white, lineHeight: 1.05, marginTop: 14, opacity: ease(t, 0.4, 1), transform: `translateY(${(1 - ease(t, 0.4, 1)) * 24}px)`}}>{pn.title}</div>
				<div style={{height: 3, width: 140 * ease(t, 0.55, 1.2), background: P.accent, margin: '22px 0 18px'}} />
				{pn.call && <CallUI call={pn.call} />}
				{(pn.rows || []).map(([l, v]: string[], i: number) => {
					const r = ease(t, 0.7 + i * 0.16, 1.2 + i * 0.16);
					return (
						<div key={i} style={{display: 'flex', justifyContent: 'space-between', gap: 20, borderBottom: `1px solid ${hexA(P.silver, 0.18)}`, padding: '13px 0', opacity: r, transform: `translateX(${(1 - r) * 20}px)`}}>
							<span style={{fontFamily: mono, fontSize: 21, letterSpacing: 3, color: P.silver}}>{l}</span>
							<span style={{fontFamily: sans, fontWeight: 600, fontSize: 27, color: P.white, textAlign: 'right'}}>{v}</span>
						</div>
					);
				})}
			</div>
		</AbsoluteFill>
	);
};

/* ---------------- phone call / real audio UI: waveform + quote revealed word by word */
const CallUI: React.FC<{call: any}> = ({call}) => {
	const {f, t} = useT();
	const a = ease(t, 0.5, 1.0);
	const talking = call.words.some((w: any) => t >= w.s && t < w.e + 0.15);
	return (
		<div style={{opacity: a, transform: `translateY(${(1 - a) * 16}px)`}}>
			<div style={{display: 'flex', alignItems: 'center', gap: 16, padding: '16px 20px', borderRadius: 14, background: hexA(P.ink, 0.6), border: `1px solid ${hexA(P.glow, 0.22)}`}}>
				<div style={{width: 52, height: 52, borderRadius: 26, background: P.accent, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 0 ${talking ? 30 : 0}px ${P.accent}`}}>
					<svg width="26" height="26" viewBox="0 0 24 24"><path d="M6.6 10.8a15.1 15.1 0 006.6 6.6l2.2-2.2a1 1 0 011-.25 11.4 11.4 0 003.6.6 1 1 0 011 1V20a1 1 0 01-1 1A17 17 0 013 4a1 1 0 011-1h3.5a1 1 0 011 1 11.4 11.4 0 00.6 3.6 1 1 0 01-.25 1z" fill="#fff" /></svg>
				</div>
				<div style={{flex: 1}}>
					<div style={{fontFamily: sans, fontWeight: 700, fontSize: 28, color: P.white}}>{call.who}</div>
					<div style={{fontFamily: mono, fontSize: 18, color: P.silver, letterSpacing: 2}}>{call.status}</div>
				</div>
				<div style={{display: 'flex', alignItems: 'center', gap: 4, height: 50}}>
					{Array.from({length: 16}).map((_, i) => {
						const h = talking ? 8 + 40 * Math.abs(Math.sin(f * 0.55 + i * 1.7) * Math.sin(f * 0.23 + i)) : 6;
						return <div key={i} style={{width: 4, height: h, borderRadius: 2, background: i % 3 ? P.glow : P.accent}} />;
					})}
				</div>
			</div>
			<div style={{marginTop: 26, fontFamily: sans, fontWeight: 600, fontSize: 38, lineHeight: 1.3, color: P.white}}>
				{'“'}{call.words.map((w: any, i: number) => <span key={i} style={{opacity: t >= w.s ? 1 : 0.18, color: t >= w.s && t < w.e + 0.1 ? P.glow : P.white}}>{w.w}{i < call.words.length - 1 ? ' ' : ''}</span>)}{'”'}
			</div>
			<div style={{fontFamily: mono, fontSize: 18, letterSpacing: 3, color: P.silver, marginTop: 14, opacity: ease(t, 1.2, 1.8)}}>{call.src}</div>
		</div>
	);
};

/* ---------------- chapter card */
const Chapter: React.FC<{sh: Shot}> = ({sh}) => {
	const {t} = useT();
	const a = ease(t, 0.15, 0.8); const b = ease(t, 0.35, 1.1); const c = ease(t, 0.6, 1.4);
	return (
		<AbsoluteFill>
			<Bg sh={sh} dim={0.72} blur={14} archive={!!sh.archive} />
			<AbsoluteFill style={{background: `radial-gradient(ellipse 60% 50% at 50% 50%, ${hexA(P.accent, 0.15)}, transparent 70%)`}} />
			<AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
				<div style={{fontFamily: mono, fontSize: 26, letterSpacing: 14, color: P.glow, opacity: a}}>{sh.num}</div>
				<div style={{width: 520 * b, height: 2, background: `linear-gradient(90deg, transparent, ${P.accent}, ${P.glow}, ${P.accent}, transparent)`, margin: '24px 0 26px'}} />
				<div style={{overflow: 'hidden'}}><div style={{fontFamily: sans, fontWeight: 800, fontSize: 120, letterSpacing: 10, color: P.white, transform: `translateY(${(1 - b) * 105}%)`}}>{sh.title}</div></div>
				{sh.sub && <div style={{fontFamily: sans, fontWeight: 500, fontSize: 32, color: P.silver, marginTop: 22, opacity: c, letterSpacing: 2}}>{sh.sub}</div>}
			</AbsoluteFill>
		</AbsoluteFill>
	);
};

/* ---------------- big quote over blurred clip */
const Quote: React.FC<{sh: Shot}> = ({sh}) => {
	const {t} = useT();
	const ws: string[] = sh.quote.split(' ');
	return (
		<AbsoluteFill>
			<Bg sh={sh} dim={0.6} blur={16} archive={!!sh.archive} />
			<AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', padding: '0 220px'}}>
				<div style={{fontFamily: mono, fontSize: 24, letterSpacing: 10, color: P.glow, opacity: ease(t, 0.1, 0.5), marginBottom: 30}}>{sh.kicker}</div>
				<div style={{fontFamily: sans, fontWeight: 700, fontSize: 92, lineHeight: 1.15, color: P.white, textAlign: 'center'}}>
					{'“'}{ws.map((w, i) => { const r = ease(t, 0.3 + i * 0.12, 0.7 + i * 0.12); return <span key={i} style={{display: 'inline-block', opacity: r, transform: `translateY(${(1 - r) * 20}px)`, filter: `blur(${(1 - r) * 8}px)`, marginRight: i < ws.length - 1 ? 22 : 0}}>{w}</span>; })}{'”'}
				</div>
				{sh.who && <div style={{fontFamily: sans, fontWeight: 500, fontSize: 30, color: P.silver, marginTop: 34, opacity: ease(t, 0.6 + ws.length * 0.12, 1.2 + ws.length * 0.12)}}>{sh.who}</div>}
			</AbsoluteFill>
		</AbsoluteFill>
	);
};

/* ---------------- wordmark reveal (a name, product, mission...) */
const Brand: React.FC<{sh: Shot}> = ({sh}) => {
	const {t} = useT();
	const word: string = sh.word;
	const line = ease(t, 0.9, 1.6);
	const sweep = interpolate(t, [0.6, 1.8], [-30, 130], cl);
	const fs = word.length <= 6 ? 230 : word.length <= 9 ? 180 : 130;
	return (
		<AbsoluteFill>
			<Bg sh={sh} dim={0.55} blur={6} archive={!!sh.archive} />
			<AbsoluteFill style={{background: `radial-gradient(ellipse 55% 45% at 50% 50%, ${hexA(P.accent, 0.25)}, transparent 70%)`}} />
			<AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
				<div style={{fontFamily: mono, fontSize: 22, letterSpacing: 10, color: P.glow, opacity: ease(t, 0.05, 0.5), marginBottom: 26}}>{sh.kicker}</div>
				<div style={{display: 'flex', position: 'relative'}}>
					{word.split('').map((ch, i) => {
						const r = ease(t, 0.15 + i * 0.09, 0.85 + i * 0.09);
						return <span key={i} style={{fontFamily: sans, fontWeight: 800, fontSize: fs, letterSpacing: fs / 5, color: P.white, opacity: r, filter: `blur(${(1 - r) * 18}px)`, whiteSpace: 'pre',
							transform: `translateY(${(1 - r) * 30}px)`, backgroundImage: `linear-gradient(100deg, ${P.white} ${sweep - 12}%, ${P.glow} ${sweep}%, ${P.white} ${sweep + 12}%)`,
							WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent'}}>{ch}</span>;
					})}
				</div>
				<div style={{width: 900 * line, height: 2, background: `linear-gradient(90deg, transparent, ${P.glow}, transparent)`, marginTop: 18}} />
				<div style={{fontFamily: sans, fontWeight: 500, fontSize: 30, letterSpacing: 8, color: P.silver, marginTop: 24, opacity: ease(t, 1.1, 1.7)}}>{sh.sub}</div>
			</AbsoluteFill>
		</AbsoluteFill>
	);
};

/* ---------------- stat cards (numbers count up on the spoken word) */
const Stat: React.FC<{sh: Shot}> = ({sh}) => {
	const {f, t} = useT();
	return (
		<AbsoluteFill>
			<Bg sh={sh} dim={0.6} blur={18} archive={!!sh.archive} />
			<AbsoluteFill style={{background: hexA(P.ink, 0.4)}} />
			<div style={{position: 'absolute', left: 0, right: 0, top: 150, textAlign: 'center', fontFamily: mono, fontSize: 22, letterSpacing: 8, color: P.glow, opacity: ease(t, 0.1, 0.6)}}>{sh.kicker}</div>
			<AbsoluteFill style={{flexDirection: 'row', alignItems: 'center', justifyContent: 'center'}}>
				{sh.stats.map((st: any, i: number) => {
					const fr = f - st.t * FPS; const a = ease(fr / FPS, 0, 0.6);
					const m = /^([^0-9]*)([0-9.,]+)(.*)$/.exec(st.v) || ['', '', '0', ''];
					const raw = m[2].replace(/,/g, ''); const comma = m[2].includes(',');
					const num = parseFloat(raw); const dec = (raw.split('.')[1] || '').length; const plus = m[3];
					let n = interpolate(fr, [0, 22], [0, num], {...cl, easing: eOut}).toFixed(dec);
					if (comma) n = Number(n).toLocaleString('en-US', {minimumFractionDigits: dec, maximumFractionDigits: dec});
					const val = m[1] + n;
					const n3 = sh.stats.length >= 3; const fs = st.v.length <= 3 ? (n3 ? 210 : 250) : st.v.length <= 4 ? (n3 ? 170 : 210) : st.v.length <= 6 ? (n3 ? 130 : 170) : (n3 ? 100 : 130);
					return (
						<React.Fragment key={i}>
							{i > 0 && <div style={{width: 1, height: 360 * ease(t, 0.2, 0.9), background: hexA(P.silver, 0.35), margin: n3 ? '0 50px' : '0 110px'}} />}
							<div style={{width: n3 ? 460 : 560, textAlign: 'center', opacity: a, transform: `translateY(${(1 - a) * 30}px)`}}>
								<div style={{fontFamily: sans, fontWeight: 300, fontSize: fs, lineHeight: 1, color: P.white, fontVariantNumeric: 'tabular-nums', letterSpacing: -6, whiteSpace: 'nowrap'}}>{val}<span style={{color: P.glow}}>{plus}</span></div>
								<div style={{height: 3, width: 240 * ease(fr / FPS, 0.2, 0.9), background: P.accent, margin: '18px auto 22px'}} />
								<div style={{fontFamily: sans, fontWeight: 700, fontSize: 40, letterSpacing: 10, color: P.white}}>{st.u}</div>
								<div style={{fontFamily: sans, fontWeight: 500, fontSize: 26, color: P.silver, marginTop: 10, opacity: ease(fr / FPS, 0.4, 1)}}>{st.d}</div>
							</div>
						</React.Fragment>
					);
				})}
			</AbsoluteFill>
		</AbsoluteFill>
	);
};

/* ---------------- triptych (three moments, labelled, each lands on a spoken word) */
const Tri: React.FC<{sh: Shot}> = ({sh}) => {
	const {t} = useT();
	const W = 540, H = 620, G = 36, L0 = (1920 - (3 * W + 2 * G)) / 2;
	const last = sh.panels.reduce((m: number, p: any, i: number) => (t >= p.at ? i : m), 0);
	return (
		<AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 30%, ${P.navy}, ${P.ink} 75%)`}}>
			<AbsoluteFill style={{opacity: 0.18, backgroundImage: `linear-gradient(${hexA(P.glow, 0.12)} 1px, transparent 1px), linear-gradient(90deg, ${hexA(P.glow, 0.12)} 1px, transparent 1px)`, backgroundSize: '80px 80px'}} />
			{sh.panels.map((p: any, i: number) => {
				const a = ease(t, p.at, p.at + 0.55);
				const focus = i === last ? 1 : 0.45;
				const lab = ease(t, p.at + 0.25, p.at + 0.85);
				return (
					<div key={i} style={{position: 'absolute', left: L0 + i * (W + G), top: 105, width: W}}>
						<div style={{width: W, height: H, borderRadius: 14, overflow: 'hidden', clipPath: `inset(${(1 - a) * 100}% 0 0 0 round 14px)`, border: `1px solid ${i === last ? hexA(P.glow, 0.55) : hexA(P.silver, 0.15)}`,
							filter: `brightness(${0.35 + 0.65 * focus})`, boxShadow: i === last ? `0 0 60px ${hexA(P.accent, 0.33)}` : 'none'}}>
							{t >= p.at - 0.05 && <Sequence from={Math.round(p.at * FPS)} layout="none"><Bg sh={sh} src={p.clip} pos={p.pos} archive={!!sh.archive} /></Sequence>}
						</div>
						<div style={{marginTop: 22, opacity: lab, transform: `translateY(${(1 - lab) * 16}px)`}}>
							<div style={{display: 'flex', alignItems: 'baseline', gap: 16}}>
								<span style={{fontFamily: mono, fontSize: 24, color: P.glow}}>{String(i + 1).padStart(2, '0')}</span>
								<span style={{fontFamily: sans, fontWeight: 700, fontSize: 40, color: P.white, letterSpacing: 1}}>{p.title}</span>
							</div>
							<div style={{fontFamily: sans, fontWeight: 500, fontSize: 24, color: P.silver, marginTop: 6, marginLeft: 46}}>{p.sub}</div>
						</div>
					</div>
				);
			})}
		</AbsoluteFill>
	);
};

/* ---------------- title (end of the cold open) */
const Title: React.FC<{sh: Shot}> = ({sh}) => {
	const {t} = useT();
	const word: string = (sh.title || 'TITLE').toUpperCase();
	const sweep = interpolate(t, [0.8, 2.4], [-30, 130], cl);
	const line = ease(t, 0.9, 1.7);
	const fs = word.length <= 10 ? 190 : word.length <= 14 ? 150 : 115;
	return (
		<AbsoluteFill>
			<Bg sh={sh} dim={0.7} blur={12} archive={!!sh.archive} />
			<AbsoluteFill style={{background: `radial-gradient(ellipse 60% 50% at 50% 50%, ${hexA(P.accent, 0.2)}, ${hexA(P.ink, 0.67)} 80%)`}} />
			<AbsoluteFill style={{alignItems: 'center', justifyContent: 'center'}}>
				<div style={{display: 'flex'}}>
					{word.split('').map((ch, i) => {
						const r = ease(t, 0.1 + i * 0.06, 0.8 + i * 0.06);
						return <span key={i} style={{fontFamily: sans, fontWeight: 800, fontSize: fs, letterSpacing: fs / 7, opacity: r, filter: `blur(${(1 - r) * 16}px)`, transform: `translateY(${(1 - r) * 26}px)`, whiteSpace: 'pre',
							backgroundImage: `linear-gradient(100deg, ${P.white} ${sweep - 14}%, ${P.glow} ${sweep}%, ${P.white} ${sweep + 14}%)`, WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent'}}>{ch}</span>;
					})}
				</div>
				<div style={{width: 1100 * line, height: 2, background: `linear-gradient(90deg, transparent, ${P.accent}, ${P.glow}, ${P.accent}, transparent)`, margin: '20px 0 30px'}} />
				{sh.sub && <div style={{fontFamily: sans, fontWeight: 600, fontSize: 44, letterSpacing: 18, color: P.glow, opacity: ease(t, 1.1, 1.8), textAlign: 'center'}}>{sh.sub.toUpperCase()}</div>}
				<div style={{fontFamily: mono, fontSize: 22, letterSpacing: 8, color: P.silver, marginTop: 34, opacity: ease(t, 1.7, 2.4)}}>{(sh.brand || `${CH.tagline} · ${CH.channel}`).toUpperCase()}</div>
			</AbsoluteFill>
		</AbsoluteFill>
	);
};

/* ---------------- captions */
const Subs: React.FC<{tl: TL}> = ({tl}) => {
	const {f} = useT(); const t = f / FPS;
	const s = tl.subs.find((x) => t >= x.s && t < x.e);
	if (!s) return null;
	return (
		<div style={{position: 'absolute', bottom: 62, width: '100%', textAlign: 'center'}}>
			{s.words.map((w, i) => {
				const on = t >= w.s && t < w.e + 0.1; const seen = t >= w.s - 0.02;
				return <span key={i} style={{display: 'inline-block', fontFamily: sans, fontWeight: 600, fontSize: 44, margin: '0 9px', color: on ? P.glow : P.white, opacity: seen ? 1 : 0.6,
					textShadow: '0 2px 4px rgba(0,0,0,0.9), 0 0 24px rgba(0,0,0,0.7)'}}>{w.w}</span>;
			})}
		</div>
	);
};

export const Doc: React.FC<DocProps> = ({slug, tl}) => {
	if (!tl) return null;
	const st = tl.style || {};
	P = {...DEFAULT_P, ...(st.palette || {})};
	sans = sansFont(st.fonts?.sans); mono = monoFont(st.fonts?.mono);
	CH = {channel: st.channel || CH.channel, tagline: st.tagline || CH.tagline};
	return (
		<AbsoluteFill style={{background: P.ink}}>
			{tl.shots.map((sh, i) => {
				const pre = sh.pre || 0;
				const from = Math.round((sh.s - pre) * FPS); const dur = Math.max(1, Math.round((sh.e - sh.s + pre) * FPS) + 1);
				const el = sh.kind === 'clip' ? <Clip sh={sh} /> : sh.kind === 'split' ? <Split sh={sh} /> : sh.kind === 'brand' ? <Brand sh={sh} />
					: sh.kind === 'stat' ? <Stat sh={sh} /> : sh.kind === 'tri' ? <Tri sh={sh} /> : sh.kind === 'chapter' ? <Chapter sh={sh} />
					: sh.kind === 'quote' ? <Quote sh={sh} /> : <Title sh={sh} />;
				return <Sequence key={i} from={from} durationInFrames={dur}><Enter tr={sh.tr} pre={pre}>{el}</Enter></Sequence>;
			})}
			{st.captions !== false && <Subs tl={tl} />}
			<AbsoluteFill style={{opacity: 0.05, background: `url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='200' height='200'><filter id='n'><feTurbulence baseFrequency='0.9'/></filter><rect width='200' height='200' filter='url(%23n)'/></svg>")`, mixBlendMode: 'overlay'}} />
			<Audio src={staticFile(`${slug}/mix.wav`)} />
		</AbsoluteFill>
	);
};

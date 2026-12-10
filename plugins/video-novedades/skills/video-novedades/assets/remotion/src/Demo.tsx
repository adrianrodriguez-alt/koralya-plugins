import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, Series, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing} from 'remotion';

// Todo lo que cambia de un cliente a otro (colores, fuente, logos, textos) llega en manifest.json (manifest.py).
type Cue = {text: string; start: number; end: number};
type Seg = {type: string; frames: number; [k: string]: any};
type Tema = {fondo: string; fondo2: string; acento: string; claro: string; texto: string; font: string; fontCss?: string};
type M = {segments: Seg[]; total: number; tema: Tema; textos: Record<string, string>; logos: {cliente?: string; empresa?: string[]};
  sfx?: {src: string; frame: number; vol: number}[]; musica?: string | null};

// Zona de vídeo: la grabación reducida (~87 %) sobre el fondo, con una franja propia para los subtítulos debajo.
const BOX = {x: 128, y: 16, w: 1664, h: 936};

const useFont = (t: Tema) => {
  const [h] = useState(() => delayRender('fuente'));
  useEffect(() => {
    let hecho = false;
    const fin = () => { if (!hecho) { hecho = true; continueRender(h); } };
    const timer = setTimeout(fin, 10000);  // sin red: se sigue con la fuente de reserva
    const cargar = () => Promise.all([400, 500, 600, 700].map(w => (document as any).fonts.load(`${w} 40px "${t.font}"`)))
      .then(() => (document as any).fonts.ready).then(() => { clearTimeout(timer); fin(); }).catch(fin);
    if (!t.fontCss) { cargar(); return; }
    // la hoja de Google Fonts tiene que estar cargada ANTES de pedir las fuentes; si no, se pinta con la de reserva
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = t.fontCss;
    l.onload = cargar; l.onerror = fin;
    document.head.appendChild(l);
  }, [h, t.font, t.fontCss]);
};

const ease = (f: number, a: number, b: number) => interpolate(f, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: (x: number) => 1 - Math.pow(1 - x, 3)});

const Subtitles: React.FC<{cues: Cue[]; band?: boolean; font: string}> = ({cues, band, font}) => {
  const f = useCurrentFrame();
  const c = cues.find(x => f >= x.start && f < x.end);
  if (!c) return null;
  const o = Math.min(ease(f, c.start, c.start + 5), 1 - ease(f, c.end - 4, c.end));
  if (band) return (
    <div style={{position: 'absolute', left: 0, right: 0, top: BOX.y + BOX.h, bottom: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', pointerEvents: 'none'}}>
      <div style={{opacity: o, maxWidth: 1500, color: '#fff', fontFamily: font, fontWeight: 500, fontSize: 37, lineHeight: 1.22, textAlign: 'center', whiteSpace: 'pre-line', letterSpacing: 0.2, paddingTop: 6}}>{c.text}</div>
    </div>
  );
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 54, pointerEvents: 'none'}}>
      <div style={{opacity: o, maxWidth: 1380, background: 'rgba(17,22,30,0.80)', color: '#fff', fontFamily: font, fontWeight: 500, fontSize: 40, lineHeight: 1.28,
        padding: '14px 30px 10px', borderRadius: 14, textAlign: 'center', whiteSpace: 'pre-line', boxShadow: '0 6px 24px rgba(0,0,0,.25)'}}>{c.text}</div>
    </AbsoluteFill>
  );
};

const Voice: React.FC<{seg: Seg}> = ({seg}) => seg.voice ? <Sequence from={seg.voiceFrom}><Audio src={staticFile(seg.voice)} volume={1} /></Sequence> : null;

const Logos: React.FC<{srcs: string[]; h?: number}> = ({srcs, h = 64}) => srcs.length ? (
  <div style={{display: 'flex', alignItems: 'center', gap: 48, background: '#fff', borderRadius: 18, padding: '20px 40px', boxShadow: '0 10px 40px rgba(0,0,0,.25)'}}>
    {srcs.map((s, i) => <React.Fragment key={s}>{i ? <div style={{width: 1, height: h * 0.8, background: '#e5e0d8'}} /> : null}<Img src={staticFile(s)} style={{height: h}} /></React.Fragment>)}
  </div>
) : null;

const fondoRad = (t: Tema) => `radial-gradient(ellipse at 50% 42%, ${t.fondo} 45%, ${t.fondo2} 100%)`;

const Intro: React.FC<{seg: Seg; m: M}> = ({seg, m}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig(); const t = m.tema, tx = m.textos;
  const sp = (d: number) => spring({frame: f - d, fps, config: {damping: 200}});
  const s1 = sp(4), s2 = sp(16), s3 = sp(30), s4 = sp(44);
  const out = 1 - ease(f, seg.frames - 12, seg.frames);
  return (
    <AbsoluteFill style={{background: fondoRad(t), alignItems: 'center', justifyContent: 'center', opacity: out, paddingBottom: 90}}>
      {m.logos.cliente ? <div style={{background: '#fff', borderRadius: 22, padding: '26px 46px', marginBottom: 34, opacity: s1, transform: `translateY(${(1 - s1) * 20}px)`, boxShadow: '0 12px 44px rgba(0,0,0,.3)'}}>
        <Img src={staticFile(m.logos.cliente)} style={{height: 110, maxWidth: 560, objectFit: 'contain'}} /></div> : null}
      <div style={{fontFamily: t.font, fontWeight: 700, fontSize: 80, color: '#fff', textAlign: 'center', lineHeight: 1.12, opacity: s2, transform: `translateY(${(1 - s2) * 24}px)`, whiteSpace: 'pre-line', maxWidth: 1500}}>{tx.intro_titulo}</div>
      <div style={{width: interpolate(s3, [0, 1], [0, 240]), height: 3, background: t.acento, margin: '34px 0 26px', borderRadius: 2}} />
      <div style={{fontFamily: t.font, fontWeight: 600, fontSize: 40, color: t.claro, letterSpacing: 2, opacity: s3}}>{tx.intro_desde}</div>
      {(m.logos.empresa || []).length ? <div style={{marginTop: 56, opacity: s4, transform: `translateY(${(1 - s4) * 20}px)`, display: 'flex', alignItems: 'center', gap: 28}}>
        <div style={{fontFamily: t.font, fontSize: 24, color: 'rgba(255,255,255,.7)', letterSpacing: 3, textTransform: 'uppercase'}}>{tx.realizado}</div>
        <Logos srcs={m.logos.empresa || []} h={56} />
      </div> : null}
      <Voice seg={seg} />
      <Subtitles cues={seg.cues || []} font={t.font} />
    </AbsoluteFill>
  );
};

const Zone: React.FC<{seg: Seg; m: M}> = ({seg, m}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig(); const t = m.tema;
  const s = spring({frame: f - 2, fps, config: {damping: 200}});
  const o = Math.min(ease(f, 0, 8), 1 - ease(f, seg.frames - 9, seg.frames));
  return (
    <AbsoluteFill style={{background: t.fondo, alignItems: 'center', justifyContent: 'center', opacity: o}}>
      <div style={{fontFamily: t.font, fontSize: 28, color: t.acento, letterSpacing: 6, textTransform: 'uppercase', marginBottom: 18, opacity: s, fontWeight: 600}}>{seg.kicker}</div>
      <div style={{fontFamily: t.font, fontWeight: 700, fontSize: 96, color: '#fff', transform: `translateY(${(1 - s) * 18}px)`, opacity: s, textAlign: 'center', maxWidth: 1600}}>{seg.zone}</div>
      {seg.sub ? <div style={{fontFamily: t.font, fontSize: 34, color: t.claro, marginTop: 18, opacity: s}}>{seg.sub}</div> : null}
      <div style={{width: interpolate(s, [0, 1], [0, 180]), height: 3, background: t.acento, marginTop: 28, borderRadius: 2}} />
    </AbsoluteFill>
  );
};

// Zoom: lista de [frame, escala, origenX %, origenY %] calculada a partir de los clics reales (manifest.py).
const zoomAt = (kf: number[][] | undefined, f: number) => {
  if (!kf || !kf.length) return {s: 1, ox: 50, oy: 50};
  if (f <= kf[0][0]) return {s: kf[0][1], ox: kf[0][2], oy: kf[0][3]};
  for (let i = 0; i < kf.length - 1; i++) {
    const [a, sa, xa, ya] = kf[i], [b, sb, xb, yb] = kf[i + 1];
    if (f >= a && f <= b) {
      const p = interpolate(f, [a, b], [0, 1], {easing: Easing.inOut(Easing.cubic), extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
      return {s: sa + (sb - sa) * p, ox: xa + (xb - xa) * p, oy: ya + (yb - ya) * p};
    }
  }
  const l = kf[kf.length - 1]; return {s: l[1], ox: l[2], oy: l[3]};
};

const Point: React.FC<{seg: Seg; m: M}> = ({seg, m}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig(); const t = m.tema, tx = m.textos;
  const vidFrames = Math.floor((seg.videoDur / seg.rate) * fps) - 4;
  const mob = !!seg.mobile;
  const PH = 900, PW = Math.round(PH * 390 / 844), PX = Math.round((1920 - PW) / 2), PY = BOX.y + (BOX.h - PH) / 2;
  const vstyle = mob ? {width: PW, height: PH} : {width: BOX.w, height: BOX.h};
  const video = <OffthreadVideo src={staticFile(seg.video)} startFrom={seg.trim || 0} playbackRate={seg.rate} muted style={vstyle} />;
  const H = seg.hold || 0, fl = f - H;
  // imágenes fijas exportadas al principio y al final (Freeze sobre un vídeo cortado puede dar un fotograma blanco)
  const fixe = (src: string) => <Img src={staticFile(src)} style={vstyle} />;
  const lecture = f < H ? fixe(seg.im0) : fl < vidFrames ? <Sequence from={H} layout="none">{video}</Sequence> : fixe(seg.im1);
  const z = zoomAt(seg.zoom, f);
  const zoomed = <div style={{width: '100%', height: '100%', transform: `scale(${z.s})`, transformOrigin: `${z.ox}% ${z.oy}%`}}>{lecture}</div>;
  const big = 1 - ease(f, 70, 92);            // tarjeta de título grande los ~2,5 primeros segundos
  const sIn = spring({frame: f - 3, fps, config: {damping: 200}});
  const o = Math.min(ease(f, 0, 9), 1 - ease(f, seg.frames - 8, seg.frames));
  const num = String(seg.n).padStart(2, '0');
  const chip = mob ? {left: 150, top: 90, sc: 0.72, w: 640} : {left: BOX.x + 14, top: BOX.y + 12, sc: 0.46, w: 560};
  return (
    <AbsoluteFill style={{background: fondoRad(t), opacity: o}}>
      {mob ? (
        <div style={{position: 'absolute', left: PX - 14, top: PY - 14, width: PW + 28, height: PH + 28, borderRadius: 52, background: '#0d1118', boxShadow: '0 20px 60px rgba(0,0,0,.45), inset 0 0 0 2px #3a4252', padding: 14, boxSizing: 'border-box'}}>
          <div style={{width: PW, height: PH, borderRadius: 40, overflow: 'hidden', background: '#fff'}}>{zoomed}</div>
        </div>
      ) : (
        <div style={{position: 'absolute', left: BOX.x, top: BOX.y, width: BOX.w, height: BOX.h, borderRadius: 14, overflow: 'hidden', boxShadow: '0 14px 44px rgba(0,0,0,.42), 0 0 0 1px rgba(255,255,255,.06)', background: '#fff'}}>
          {zoomed}
        </div>
      )}
      {mob ? <div style={{position: 'absolute', left: PX + PW + 70, top: PY + 40, fontFamily: t.font, fontSize: 26, color: 'rgba(255,255,255,.6)', letterSpacing: 4, textTransform: 'uppercase', opacity: 1 - big}}>{tx.movil}</div> : null}
      <AbsoluteFill style={{background: `rgba(17,22,30,${0.42 * big})`, pointerEvents: 'none'}} />
      <div style={{position: 'absolute', left: interpolate(big, [0, 1], [chip.left, 380]), top: interpolate(big, [0, 1], [chip.top, 290]),
        transform: `scale(${interpolate(big, [0, 1], [chip.sc, 1])}) translateX(${(1 - sIn) * -40}px)`, transformOrigin: 'top left', opacity: sIn,
        background: '#fff', borderRadius: 22, padding: '28px 42px 26px', boxShadow: `0 ${interpolate(big, [0, 1], [8, 30])}px ${interpolate(big, [0, 1], [24, 80])}px rgba(17,22,30,${interpolate(big, [0, 1], [0.35, 0.45])})`,
        borderLeft: `8px solid ${t.acento}`, width: interpolate(big, [0, 1], [chip.w, 1160]), boxSizing: 'border-box'}}>
        <div style={{fontFamily: t.font, fontSize: 26, color: t.acento, letterSpacing: 4, textTransform: 'uppercase', fontWeight: 700}}>{num} · {seg.zone}</div>
        <div style={{fontFamily: t.font, fontWeight: 700, fontSize: 58, color: t.texto, lineHeight: 1.1, marginTop: 8, overflowWrap: 'break-word'}}>{seg.titre}</div>
        {seg.sous ? <div style={{fontFamily: t.font, fontSize: 32, color: '#6b7280', marginTop: interpolate(big, [0, 1], [0, 14]), maxHeight: interpolate(big, [0, 1], [0, 90]), overflow: 'hidden', opacity: big}}>{seg.sous}</div> : null}
      </div>
      <div style={{position: 'absolute', left: 64, top: BOX.y + BOX.h / 2, transform: 'translate(-50%, -50%) rotate(-90deg)', whiteSpace: 'nowrap', fontFamily: t.font, fontSize: 17, color: 'rgba(255,255,255,.42)', letterSpacing: 3, textTransform: 'uppercase'}}>{tx.lateral}</div>
      <Voice seg={seg} />
      <Subtitles cues={seg.cues || []} band font={t.font} />
    </AbsoluteFill>
  );
};

const Outro: React.FC<{seg: Seg; m: M}> = ({seg, m}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig(); const t = m.tema, tx = m.textos;
  const s = spring({frame: f - 4, fps, config: {damping: 200}});
  const o = Math.min(ease(f, 0, 10), 1 - ease(f, seg.frames - 18, seg.frames));
  const logos = [...(m.logos.cliente ? [m.logos.cliente] : []), ...(m.logos.empresa || [])];
  return (
    <AbsoluteFill style={{background: fondoRad(t), alignItems: 'center', justifyContent: 'center', opacity: o, paddingBottom: 90}}>
      <div style={{fontFamily: t.font, fontSize: 30, color: t.acento, letterSpacing: 6, textTransform: 'uppercase', opacity: s, fontWeight: 600}}>{tx.outro_kicker}</div>
      <div style={{fontFamily: t.font, fontWeight: 700, fontSize: 76, color: '#fff', margin: '18px 0 14px', opacity: s, transform: `translateY(${(1 - s) * 16}px)`, textAlign: 'center', maxWidth: 1600}}>{tx.outro_titulo}</div>
      {tx.outro_enlace ? <div style={{fontFamily: t.font, fontSize: 34, color: t.claro, opacity: s, letterSpacing: 0.5}}>{tx.outro_enlace}</div> : null}
      <div style={{marginTop: 60, opacity: s}}><Logos srcs={logos} h={56} /></div>
      <Voice seg={seg} />
      <Subtitles cues={seg.cues || []} font={t.font} />
    </AbsoluteFill>
  );
};

export const Demo: React.FC<{m: M}> = ({m}) => {
  useFont(m.tema);
  // música: suave, más baja mientras habla la voz (ducking)
  const voiced: [number, number][] = []; let t0 = 0;
  for (const s of m.segments) {
    if (s.voice) for (const c of (s.cues || [])) voiced.push([t0 + c.start - 6, t0 + c.end + 6]);
    t0 += s.frames;
  }
  const musicVol = (fr: number) => {
    const base = voiced.some(([a, b]) => fr >= a && fr <= b) ? 0.09 : 0.22;
    return base * interpolate(fr, [m.total - 60, m.total], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})
      * interpolate(fr, [0, 45], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  };
  return (
    <AbsoluteFill style={{background: m.tema.fondo}}>
      {m.musica ? <Audio src={staticFile(m.musica)} loop volume={musicVol} /> : null}
      {(m.sfx || []).map((x, i) => <Sequence key={'sfx' + i} from={x.frame} durationInFrames={90} layout="none"><Audio src={staticFile(x.src)} volume={x.vol} /></Sequence>)}
      <Series>
        {m.segments.map((s, i) => (
          <Series.Sequence key={i} durationInFrames={s.frames}>
            {s.type === 'intro' ? <Intro seg={s} m={m} /> : s.type === 'zone' ? <Zone seg={s} m={m} /> : s.type === 'point' ? <Point seg={s} m={m} /> : <Outro seg={s} m={m} />}
          </Series.Sequence>
        ))}
      </Series>
    </AbsoluteFill>
  );
};

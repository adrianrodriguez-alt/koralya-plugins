import React from 'react';
import {Composition} from 'remotion';
import {Demo} from './Demo';
import manifest from './manifest.json';

// Vídeo completo: intro → (zona) → puntos → cierre. 1920×1080, 30 i/s. Todo sale de manifest.json (manifest.py).
export const RemotionRoot: React.FC = () => (
  <Composition id="Demo" component={Demo} durationInFrames={(manifest as any).total} fps={30} width={1920} height={1080}
    defaultProps={{m: manifest as any}} />
);

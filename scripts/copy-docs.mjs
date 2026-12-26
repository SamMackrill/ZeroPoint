import { cp, mkdir } from 'node:fs/promises';
import { extname, relative, sep } from 'node:path';
await mkdir('dist/docs', { recursive: true });
// A filesystem copy bypasses .gitignore. Keep the working notes and personal
// source copies used by the offline field guide out of the public build.
const localSources = new Set([
  'zero-point-universe-ai-handoff.md',
  'Ray Fleming Videos',
  'scans/Goodbye Quarks',
  'Goodbye Quarks_ The Onium Theory.pdf',
  'papers/background/Eddington’s Mass-Luminosity Relationship.pdf',
  'papers/background/Is the electron a photon with toroidal topology (Williamson and van der Mark 1997).pdf',
  'papers/background/On the nature of the photon and the electron (Williamson 2015).pdf',
  'papers/background/Original_Papers_In_Quantum_Physics_-_Max_Planck.pdf',
  'papers/background/PlanckConstantAndTheNatureOfLight_V3.pdf',
  'papers/background/ReinterpretingLight.pdf',
  'papers/background/Williamson_electronToroidalMotion.pdf',
].map(path => path.toLowerCase()));
await cp('docs', 'dist/docs', {
  recursive: true,
  filter: source => !localSources.has(relative('docs', source).split(sep).join('/').toLowerCase()),
});
await cp('images', 'dist/images', { recursive: true });
// The Vortex lab: its front page, then the self-contained pages it opens. The archives beside them stay in the repo.
await cp('sim/williamson_fleming/site', 'dist/vortex-lab', { recursive: true });
await cp('sim/williamson_fleming/output', 'dist/vortex-lab', { recursive: true, filter: source => ['', '.html'].includes(extname(source)) });

import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { expect, it } from 'vitest';
import { FIELD_GUIDE } from '../src/app/fieldGuide';

const root = join(__dirname, '..');

it('copies public sources without publishing the local reading archive', () => {
  const cwd = mkdtempSync(join(tmpdir(), 'zeropoint-docs-'));
  const shared = [FIELD_GUIDE, 'docs/papers/public.pdf', 'docs/scans/other.png', 'images/icon.svg'];
  const personal = [
    'docs/zero-point-universe-ai-handoff.md',
    'docs/Ray Fleming Videos/talk.mp4',
    'docs/Ray Fleming Videos/Reactions/reply.mp4',
    'docs/scans/Goodbye Quarks/edition.png',
    'docs/Goodbye Quarks_ The Onium Theory.pdf',
    ...[
      'Eddington’s Mass-Luminosity Relationship.pdf',
      'Is the electron a photon with toroidal topology (Williamson and van der Mark 1997).pdf',
      'On the nature of the photon and the electron (Williamson 2015).pdf',
      'Original_Papers_In_Quantum_Physics_-_Max_Planck.pdf',
      'PlanckConstantAndTheNatureOfLight_V3.pdf',
      'ReinterpretingLight.pdf',
      'Williamson_electronToroidalMotion.pdf',
    ].map(name => 'docs/papers/background/' + name),
  ];
  try {
    for (const file of [...shared, ...personal]) {
      const target = join(cwd, file);
      mkdirSync(dirname(target), { recursive: true });
      writeFileSync(target, 'fixture');
    }
    execFileSync(process.execPath, [join(root, 'scripts/copy-docs.mjs')], { cwd });
    for (const file of shared) expect(existsSync(join(cwd, 'dist', file)), file).toBe(true);
    for (const file of personal) expect(existsSync(join(cwd, 'dist', file)), file).toBe(false);
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});

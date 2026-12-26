import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { expect, it } from 'vitest';
import { FIELD_GUIDE } from '../src/app/fieldGuide';

const root = join(__dirname, '..');

it('copies public sources without publishing the local reading archive', () => {
  const cwd = mkdtempSync(join(tmpdir(), 'zeropoint-docs-'));
  const shared = [FIELD_GUIDE, 'docs/papers/public.pdf', 'docs/scans/other.png', 'images/icon.svg'];
  // The Vortex lab's pages are published; the data they were built from stays in the repo.
  const lab = ['site/index.html', 'site/move.webp', 'site/draft.webp', 'output/vortex_lab.html', 'output/pivot.json', 'output/preview.html', 'output/notes'];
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
    for (const file of [...shared, ...personal, ...lab.map(name => 'sim/williamson_fleming/' + name)]) {
      const target = join(cwd, file);
      mkdirSync(dirname(target), { recursive: true });
      writeFileSync(target, file.endsWith('site/index.html') ? '<a href="../">Home</a><a href="vortex_lab.html#ball/live"><img src="move.webp"></a>' : 'fixture');
    }
    execFileSync(process.execPath, [join(root, 'scripts/copy-docs.mjs')], { cwd });
    for (const file of shared) expect(existsSync(join(cwd, 'dist', file)), file).toBe(true);
    for (const file of personal) expect(existsSync(join(cwd, 'dist', file)), file).toBe(false);
    expect(readdirSync(join(cwd, 'dist/vortex-lab')).sort()).toEqual(['index.html', 'move.webp', 'vortex_lab.html']);
    // A page the front page opens can't go missing unnoticed.
    rmSync(join(cwd, 'sim/williamson_fleming/output/vortex_lab.html'));
    expect(() => execFileSync(process.execPath, [join(root, 'scripts/copy-docs.mjs')], { cwd, stdio: 'pipe' })).toThrow(/vortex_lab\.html/);
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});

it('links from the Vortex lab’s front page only to pages that are published', () => {
  const lab = join(root, 'sim/williamson_fleming');
  const page = readFileSync(join(lab, 'site/index.html'), 'utf8');
  const links = [...page.matchAll(/(?:href|src)="([^"#]+)/g)].map(m => m[1]);
  expect(links.length).toBeGreaterThan(20);
  for (const link of links) {
    // The laboratory and the companion are built from the entry pages in the root.
    const places = link.startsWith('../') ? [join(root, link.slice(3), link.endsWith('/') ? 'index.html' : '')] : ['site', 'output'].map(folder => join(lab, folder, link));
    expect(places.some(existsSync), link).toBe(true);
  }
});

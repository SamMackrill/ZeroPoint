// What the Vortex lab publishes: its front page, and the pages and pictures that page names. Shared by the build, the publisher and the dev server.
import { existsSync } from 'node:fs';
import { join } from 'node:path';

const HOME = 'sim/williamson_fleming';

/** Names of the files the front page opens or shows from its own folder. Links to the rest of the site are left out. */
export function labFiles(page) {
  const names = [...page.matchAll(/(?:href|src)="([^"#]+)/g)].map(m => m[1]).filter(link => !link.startsWith('../') && !/^[a-z]+:/i.test(link));
  const odd = names.find(name => !/^\w[\w.-]*$/.test(name));
  if (odd) throw new Error(`The Vortex lab's front page links to ${odd}, which isn't a file beside it.`);
  return [...new Set(names)];
}

/** Where a published file comes from: the front page and its pictures are in `site`, the pages it opens in `output`. */
export function labSource(name, root = '.') {
  return [join(root, HOME, 'site', name), join(root, HOME, 'output', name)].find(path => existsSync(path));
}

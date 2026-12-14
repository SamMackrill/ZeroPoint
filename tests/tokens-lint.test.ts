import { readFileSync, readdirSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { describe, expect, it } from 'vitest';
import { renderPalette } from '../scripts/sync-palette.mjs';
import { readTokens } from '../scripts/tokens-preview.mjs';

const root = join(__dirname, '..');
const tokensFile = join(root, 'src', 'ui', 'tokens.css');
const tokensCss = readFileSync(tokensFile, 'utf8');

/** List every file under `dir` matching `match`, recursively. */
function walk(match: RegExp, dir = join(root, 'src')): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap(entry => entry.isDirectory() ? walk(match, join(dir, entry.name)) : match.test(entry.name) ? [join(dir, entry.name)] : []);
}
const rel = (file: string) => relative(root, file).split(sep).join('/');

/** Split a selector at characters matching `at`, outside parentheses and brackets. */
function splitTopLevel(text: string, at: RegExp): string[] {
  const parts: string[] = [];
  let depth = 0, current = '';
  for (const ch of text) {
    if (ch === '(' || ch === '[') depth++;
    else if ((ch === ')' || ch === ']') && depth > 0) depth--;
    if (depth === 0 && at.test(ch)) { parts.push(current); current = ''; } else current += ch;
  }
  return [...parts, current].map(p => p.trim()).filter(Boolean);
}

/** Selectors of rules that colour non-svg text with --text-4. */
function text4Offenders(css: string): string[] {
  let selector = '', pending: string[] = [];
  return css.split('\n').flatMap(line => {
    const trimmed = line.trim();
    if (trimmed.endsWith('{')) { selector = [...pending, trimmed.slice(0, -1).trim()].join(' '); pending = []; }
    else if (trimmed.endsWith(',')) pending.push(trimmed);
    else pending = [];
    const svgOnly = splitTopLevel(selector, /,/).every(part => /^svg(?![\w-])/.test(splitTopLevel(part, /[\s>+~]/).pop() ?? ''));
    return /^\s*color:\s*var\(--text-4\)/.test(line) && !svgOnly ? [selector] : [];
  });
}

/** WCAG relative luminance and contrast ratio for #rrggbb colours. */
function contrast(a: string, b: string) {
  const lum = (hex: string) => {
    const [r, g, bl] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(c => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * bl;
  };
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

describe('design tokens and palette', () => {
  const defined = new Set([...tokensCss.matchAll(/^\s*(--[\w-]+):/gm)].map(m => m[1]));
  const cssFiles = walk(/\.css$/).filter(file => file !== tokensFile).map(file => [rel(file), readFileSync(file, 'utf8')] as const);

  it('stylesheets use defined tokens (no colour literals), keep readable text off --text-4, and use the type scale', () => {
    const literals: string[] = [], unknownVars: string[] = [], badText4: string[] = [], badSizes: string[] = [];
    for (const [name, css] of cssFiles) {
      for (const hit of css.match(/#[0-9a-f]{3,8}\b|rgba?\(|hsla?\(/gi) ?? []) literals.push(`${name}: ${hit}`);
      for (const m of css.matchAll(/var\((--[\w-]+)\)/g)) if (m[1] !== '--mono' && !defined.has(m[1])) unknownVars.push(`${name}: ${m[1]}`);
      for (const sel of text4Offenders(css)) badText4.push(`${name}: ${sel}`);
      for (const m of css.matchAll(/^\s*(?:font-size|font):[^;]*?(?:^|\s|:)(\d+(?:\.\d+)?)px/gm)) if (Number(m[1]) < 16) badSizes.push(`${name}: ${m[1]}px`);
    }
    expect(literals, 'raw colour literals').toEqual([]);
    expect(unknownVars, 'undefined CSS variables').toEqual([]);
    expect(badText4, '--text-4 used on non-svg text').toEqual([]);
    expect(badSizes, 'literal font sizes below 16px').toEqual([]);
  });

  it('text tokens meet WCAG AA (4.5:1) on every surface, and --text-4 stays decorative', () => {
    const token = (name: string) => {
      const match = new RegExp(`--${name}:\\s*(#[0-9a-fA-F]{6})`).exec(tokensCss);
      if (!match) throw new Error(`No --${name} in tokens.css`);
      return match[1];
    };
    for (const text of ['text', 'text-2', 'text-3', 'accent', 'accent-2', 'danger']) {
      for (const surface of ['bg-0', 'bg-1', 'bg-2', 'bg-3']) expect(contrast(token(text), token(surface)), `--${text} on --${surface}`).toBeGreaterThanOrEqual(4.5);
    }
    expect(contrast(token('text-4'), token('bg-1'))).toBeLessThan(4.5);
    expect(tokensCss).toMatch(/--text-4:[^;]+;\s*\/\*[^*]*decorative/);
  });

  it('palette.ts matches tokens.css and no other TS file uses hex colour literals', () => {
    const paletteFile = join(root, 'src', 'ui', 'palette.ts');
    expect(readFileSync(paletteFile, 'utf8')).toBe(renderPalette(readTokens(tokensCss)));
    const offenders: string[] = [];
    for (const file of walk(/\.tsx?$/)) {
      if (file === paletteFile) continue;
      for (const hit of readFileSync(file, 'utf8').match(/['"`]#[0-9a-f]{3,8}['"`]/gi) ?? []) offenders.push(`${rel(file)}: ${hit}`);
    }
    expect(offenders).toEqual([]);
  });
});

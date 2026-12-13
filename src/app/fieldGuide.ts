import type { LabId } from '../book/types';

/** Relative to the project root. The reading guide at book/#/guide is a different page. */
export const FIELD_GUIDE = 'docs/fleming-field-guide.html';

/** Guide sections paired with the scenarios linked from their text. */
export const GUIDE_TOPICS: Record<LabId, Record<string, string>> = {
  medium: { balanced: 'premises', sparse: 'balance', dense: 'balance', slow: 'oscillator' },
  light: { induction: 'photon', absorption: 'replacement' },
  'double-slit': { slits: 'apertures', open: 'apertures', 'light-speed': 'reach' },
  electron: {
    stationary: 'field-map', spin: 'circulation', moving: 'current', proton: 'zones',
    'charge-flux': 'electric', 'radius-limit': 'lever', 'mass-shell': 'band',
  },
  casimir: { 'electron-electron': 'electron-gap', 'electron-proton': 'sphere' },
  vdw: { induced: 'plates', correlated: 'plates', pressure: 'plates' },
};

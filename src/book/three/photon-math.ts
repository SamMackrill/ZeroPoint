// The geometry of Figure 19-2's 3D scene, kept apart from it so the chapter and tests can use it without loading three.js.
// Lengths are in photon wavelengths; angles in radians, turned in the x-y plane about z.

/** Record of the transverse moment at the passing front, in photon wavelengths (Figs. 5-1 and 19-2). */
export function photonTrace(distance: number) {
  const projection = Math.sin(2 * Math.PI * distance);
  return projection * Math.abs(projection);
}

/** Viewed from +z, +x travel with E up requires B out of the page. */
export const photonTurn = (index: number, age: number) => (index % 2 === 0 ? 1 : -1) * 180 * age;

/** Where the photon's central zeptons appear along its path: one each half wavelength, from `PATH_START` for `PATH_SITES` sites. */
export const PATH_START = -3, PATH_SITES = 13;

/** The x of the central zepton in its `n`-th lifetime: at the midpoint of the `n`-th half-wavelength interval along x. */
export const centralX = (n: number) => PATH_START + 0.5 * ((((n % PATH_SITES) + PATH_SITES) % PATH_SITES) + 0.5);

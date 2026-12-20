// Same pure functions in the offline lab and the physics tests. Use c = 1 and keV.
export const collisionPhysics = (() => {
  const mass = 510.99895069;  // 2022 CODATA, electron rest energy in keV
  const radius = 2.8179403205; // classical electron radius in fm
  const threshold = 2 * mass;
  const radians = Math.PI / 180;

  // Unpolarised, two real photons. This is an area, never a per-shot probability.
  function crossSection(w) {
    if (w <= threshold) return 0;
    const q = (threshold / w) ** 2;
    const beta = Math.sqrt(1 - q);
    const shape = (3 - beta ** 4) * 2 * Math.atanh(beta) - 2 * beta * (2 - beta ** 2);
    return 10 * Math.PI * radius ** 2 / 2 * q * shape; // 1 fm² = 10 mb
  }

  // Lorentz boost of (energy, px, py) for a planar event.
  function boost([energy, x, y], bx, by, gamma) {
    const dot = bx * x + by * y;
    const k = gamma * energy + gamma ** 2 / (gamma + 1) * dot;
    return [gamma * (energy + dot), x + k * bx, y + k * by];
  }

  function event(a, b, angle, scatter) {
    if (![a, b, angle, scatter].every(Number.isFinite) || a <= 0 || b <= 0 ||
        angle < 0 || angle > 180 || scatter < 0 || scatter > 180) {
      throw new RangeError("Use positive photon energies and angles from 0 to 180 degrees.");
    }
    // The lab y axis bisects the incident directions. Photon A travels toward +x.
    const x = Math.sin(angle * radians / 2);
    const y = angle === 180 ? 0 : Math.cos(angle * radians / 2);
    const incoming = [[a, a * x, a * y], [b, -b * x, b * y]];
    const w = 2 * Math.sqrt(a * b) * x;
    const boundary = Math.abs(w - threshold) <= 16 * Number.EPSILON * threshold;
    const state = boundary ? "threshold" : w > threshold ? "open" : "below";
    const sigma = state === "open" ? crossSection(w) : 0;
    if (state === "below") return {incoming, w, state, sigma, outgoing: null};

    const gamma = (a + b) / w;
    const bx = x * (a - b) / (a + b);
    const [, ax, ay] = boost(incoming[0], -bx, -y, gamma);
    const phi = Math.atan2(ay, ax) + scatter * radians;
    const energy = w / 2;
    const p = boundary ? 0 : Math.sqrt((energy - mass) * (energy + mass));
    const px = p * Math.cos(phi), py = p * Math.sin(phi);
    const outgoing = [boost([energy, px, py], bx, y, gamma),
                      boost([energy, -px, -py], bx, y, gamma)];
    return {incoming, w, state, sigma, outgoing, speed: p / energy};
  }

  // Two ideal circular plane waves along ±z, with B = k̂ × E. The sign of
  // the second polarisation is defined about its own direction of travel.
  function waves(z, t, same, phase = 0, ratio = 1) {
    const a = 2 * Math.PI * (z - t);
    const b = 2 * Math.PI * (-z - t) + phase * radians;
    const x = Math.cos(a), y = Math.sin(a);
    const u = ratio * Math.cos(b), v = (same ? -1 : 1) * ratio * Math.sin(b);
    const E = [x + u, y + v], B = [-y + v, x - u];
    const energy = (E[0] ** 2 + E[1] ** 2 + B[0] ** 2 + B[1] ** 2) / 2;
    return {E, B, energy, dot: (E[0] * B[0] + E[1] * B[1]) / energy,
            flow: (E[0] * B[1] - E[1] * B[0]) / energy};
  }

  return {mass, threshold, crossSection, event, waves};
})();

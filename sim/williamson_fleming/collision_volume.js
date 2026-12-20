// Orthographic line integrals through measured cell-centred energy density.
// With zero yaw and pitch the beam is horizontal and the camera looks from +y.
export const collisionVolume = (() => {
  function basis(yaw, pitch) {
    const a = Math.cos(yaw), b = Math.sin(yaw);
    const c = Math.cos(pitch), d = Math.sin(pitch);
    return {right: [0, -b, a], up: [c, -a*d, -b*d], front: [d, a*c, b*c]};
  }

  // Coordinates are in voxel widths, so the caller multiplies by h for a
  // physical column density. Clip the ray at the six faces of the measured
  // volume. Extend the nearest centre for just the outermost half voxel.
  function project(density, n, view, resolution) {
    const {right, up, front} = view;
    const result = new Float32Array(resolution*resolution);
    const stride = n*n, spacing = Math.sqrt(3)*n/resolution;
    const [dx, dy, dz] = front;
    const ix = 1/(dx || 1e-20), iy = 1/(dy || 1e-20), iz = 1/(dz || 1e-20);
    const {max, min} = Math;
    const last = n-1-1e-10;
    for (let row=0; row<resolution; row++) {
      const v = (resolution/2-row-.5)*spacing;
      for (let col=0; col<resolution; col++) {
        const u = (col+.5-resolution/2)*spacing;
        const x = n/2 + u*right[0] + v*up[0];
        const y = n/2 + u*right[1] + v*up[1];
        const z = n/2 + u*right[2] + v*up[2];
        const entry = max(min(-x*ix, (n-x)*ix), min(-y*iy, (n-y)*iy), min(-z*iz, (n-z)*iz));
        const exit = min(max(-x*ix, (n-x)*ix), max(-y*iy, (n-y)*iy), max(-z*iz, (n-z)*iz));
        if (exit <= entry) continue;
        const steps = Math.ceil(2*(exit-entry)), dt = (exit-entry)/steps;
        let sum = 0;
        for (let j=0; j<steps; j++) {
          const t = entry + (j+.5)*dt;
          const a = max(0,min(last,x+t*dx-.5));
          const b = max(0,min(last,y+t*dy-.5));
          const c = max(0,min(last,z+t*dz-.5));
          const i = a|0, k = b|0, l = c|0;
          const fx = a-i, fy = b-k, fz = c-l;
          const p = i*stride+k*n+l, q = p+stride;
          const c00 = density[p]*(1-fz)+density[p+1]*fz;
          const c01 = density[p+n]*(1-fz)+density[p+n+1]*fz;
          const c10 = density[q]*(1-fz)+density[q+1]*fz;
          const c11 = density[q+n]*(1-fz)+density[q+n+1]*fz;
          sum += (c00*(1-fy)+c01*fy)*(1-fx)+(c10*(1-fy)+c11*fy)*fx;
        }
        result[row*resolution+col] = sum*dt;
      }
    }
    return result;
  }

  return {basis, project};
})();

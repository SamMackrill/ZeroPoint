"""The Lanczos steps of gradual.spectrum() on the graphics card, with the operators of gpu_torque."""
from __future__ import annotations

import math

import numpy as np
import torch

from sim.williamson_fleming.gpu_torque import SOURCE as TORQUE, HeavyGPU

GROUPS, ITEMS, BATCH = 256, 64, 16
SOURCE = f"""
/* Dot products of x with y if there is one, or else with a batch of the fields kept so far. */
kernel void against(global const real *x, global const real *y, global const KEPT *kept, int first, int slots, global double *out) {{
  local double L[{ITEMS*BATCH}]; int g=get_group_id(0), me=get_local_id(0), from=(int)(3L*N3*g/{GROUPS}), to=(int)(3L*N3*(g+1)/{GROUPS});
  double t[{BATCH}]; for(int m=0;m<{BATCH};m++) t[m]=0;
  for(int e=from+me;e<to;e+={ITEMS}) {{ double a=x[e]; if(slots==0) t[0]+=a*y[e];
    for(int m=0;m<slots;m++) t[m]+=a*kept[(ulong)(first+m)*3*N3+e]; }}
  for(int m=0;m<{BATCH};m++) L[me*{BATCH}+m]=t[m];
  barrier(CLK_LOCAL_MEM_FENCE);
  if(me<{BATCH}) {{ double s=0; for(int a=0;a<{ITEMS};a++) s+=L[a*{BATCH}+me]; out[g*{BATCH}+me]=s; }} }}
/* Take shares of the fields kept so far off x. */
kernel void without(global real *x, global const KEPT *kept, int first, int slots, constant double *share) {{
  int c=get_global_id(0); if(c>=3*N3) return; double t=x[c]; for(int m=0;m<slots;m++) t-=share[m]*kept[(ulong)(first+m)*3*N3+c]; x[c]=t; }}
kernel void keep(global const real *x, global KEPT *kept, int slot, constant double *share) {{
  int c=get_global_id(0); if(c<3*N3) kept[(ulong)slot*3*N3+c]=x[c]*share[0]; }}
kernel void bring(global const KEPT *kept, int slot, global real *x) {{ int c=get_global_id(0); if(c<3*N3) x[c]=kept[(ulong)slot*3*N3+c]; }}
/* x + share y */
kernel void tilted(global const real *x, global const real *y, real share, global real *o) {{
  int c=get_global_id(0); if(c<3*N3) o[c]=x[c]+share*y[c]; }}
/* share (F p - E q), with p and q on the edges and F and E at the vertices */
kernel void slant(global const real *p, global const real *F, global const real *q, global const real *E, real share, global real *o) {{ WHERE
  for(int d=0;d<3;d++) {{ int m=c+d*N3, e=c+(d==0?ip:d==1?jp:kp); o[m]=share/2*((F[c]+F[e])*p[m]-(E[c]+E[e])*q[m]); }} }}
/* share B + curl s */
kernel void whole(global const real *B, global const real *s, real share, global real *o) {{ WHERE
  global const real *x=s, *y=s+N3, *z=s+2*N3; real t[3]={{CX(c,jp,kp),CY(c,kp,ip),CZ(c,ip,jp)}};
  for(int d=0;d<3;d++) o[c+d*N3]=share*B[c+d*N3]+t[d]*IH; }}
"""


def lanczos(sim, p0, B, rounds):
    """<B, M B>, and the two diagonals of K in the basis that M^-1 K builds up from B, kept orthogonal under M."""
    g = HeavyGPU(sim)
    b, q, n3 = g.buffers, g.queue, g.n3
    # Rounding soon sends the later steps another way. Double precision puts that off, so use it where there is room.
    kept, wide = ("double", 24) if 24*n3*(rounds+1) < g.ctx.vram_bytes/2 else ("float", 12)
    program = g.ctx.get_program(f"spectrum {kept} {g.head}", f"{g.head}#define KEPT {kept}\n"+TORQUE+SOURCE, "float64")
    b |= {"kept": g.ctx.empty(wide*n3*(rounds+1)), "out": g.ctx.empty(8*GROUPS*BATCH), "share": g.ctx.empty(8*BATCH)}
    own = lambda name, *args: g.run(name, *args, program=program, items=3*n3)
    g.load(p0, B)
    g.tune(g.highest())

    def write(*x):
        b["share"].write(q, np.pad(np.array(x, float), (0, BATCH-len(x))))

    def dots(x, y, first=0, slots=0):
        g.run("against", x, y, "kept", first, slots, "out", program=program, sizes=dict(against=(GROUPS, ITEMS)))
        return b["out"].read(q, np.empty((GROUPS, BATCH))).sum(0)

    def momentum(x, out):
        g.run("curl", x, "v")
        g.run("turn2", "v", "G", "s")
        own("whole", x, "s", 1., out)

    def pull(out):
        """curl of the change in the restoring field when the pairs line up a little at the rate curl B."""
        g.run("curl", "B", "v")
        g.run("largest", "v", "size", items=3*n3)
        e = 1e-5/g.taken("size")
        for s, p, F in ((e, "p1", "half"), (-e, "p2", "whole")):
            own("tilted", "p", "v", s, p)
            g.run("align", p, "f", "g", "y", F, "change", "V", "Y", "top")
        own("slant", "p1", "half", "p2", "whole", 1/(2*e), "s")
        own("whole", "s", "s", 0., out)

    def solve(Pi):
        """M B = Pi"""
        g.align("p")        # G of the settled field
        g.run("zero", "B", items=3*n3)
        g.find(Pi, "Pi3", enough=1e-7)

    b["B"].write(q, torch.stack(list(B)).numpy())
    momentum("B", "Pi2")
    size = float(dots("B", "Pi2")[0])
    write(1/math.sqrt(size))
    own("keep", "B", "kept", 0, "share")
    main, side = [], []
    for k in range(rounds):
        own("bring", "kept", k, "B")
        pull("Pi1")
        solve("Pi1")
        for again in range(2):
            momentum("B", "Pi2")
            shares = np.concatenate([dots("Pi2", "Pi2", i, min(BATCH, k+1-i))[:min(BATCH, k+1-i)] for i in range(0, k+1, BATCH)])
            if not again:
                main.append(float(shares[k]))
            for i in range(0, k+1, BATCH):
                part = shares[i:i+BATCH]
                write(*part)
                own("without", "B", "kept", i, len(part), "share")
        momentum("B", "Pi2")
        side.append(math.sqrt(float(dots("B", "Pi2")[0])))
        write(1/side[-1])
        own("keep", "B", "kept", k+1, "share")
    g.most()        # so that a pair past full alignment is not laid at the next caller's door
    return size, main, side

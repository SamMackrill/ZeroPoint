"""The Lanczos steps of gradual.spectrum() on the graphics card, with the operators of gpu_torque."""
from __future__ import annotations

import math

import numpy as np
import torch

from sim.williamson_fleming.gpu_torque import HeavyGPU

GROUPS, ITEMS, BATCH = 256, 64, 16
SOURCE = f"""
/* Dot products of x with y if there is one, or else with a batch of the fields kept so far. */
kernel void against(global const real *x, global const real *y, global const float *kept, int first, int slots, global double *out) {{
  local double L[{ITEMS*BATCH}]; int g=get_group_id(0), me=get_local_id(0), from=(int)(3L*N3*g/{GROUPS}), to=(int)(3L*N3*(g+1)/{GROUPS});
  double t[{BATCH}]; for(int m=0;m<{BATCH};m++) t[m]=0;
  for(int e=from+me;e<to;e+={ITEMS}) {{ double a=x[e]; if(slots==0) t[0]+=a*y[e];
    for(int m=0;m<slots;m++) t[m]+=a*kept[(ulong)(first+m)*3*N3+e]; }}
  for(int m=0;m<{BATCH};m++) L[me*{BATCH}+m]=t[m];
  barrier(CLK_LOCAL_MEM_FENCE);
  if(me<{BATCH}) {{ double s=0; for(int a=0;a<{ITEMS};a++) s+=L[a*{BATCH}+me]; out[g*{BATCH}+me]=s; }} }}
/* Take shares of the fields kept so far off x. */
kernel void without(global real *x, global const float *kept, int first, int slots, constant double *share) {{
  int c=get_global_id(0); if(c>=3*N3) return; double t=x[c]; for(int m=0;m<slots;m++) t-=share[m]*kept[(ulong)(first+m)*3*N3+c]; x[c]=t; }}
kernel void keep(global const real *x, global float *kept, int slot, constant double *share) {{
  int c=get_global_id(0); if(c<3*N3) kept[(ulong)slot*3*N3+c]=(float)(x[c]*share[0]); }}
kernel void slant(global const real *x, global const real *y, constant double *share, global real *o) {{
  int c=get_global_id(0); if(c<3*N3) o[c]=share[0]*(x[c]-y[c]); }}
kernel void tilted(global const real *x, global const real *y, constant double *share, global real *o) {{
  int c=get_global_id(0); if(c<3*N3) o[c]=x[c]+share[0]*y[c]; }}
kernel void bring(global const float *kept, int slot, global real *x) {{ int c=get_global_id(0); if(c<3*N3) x[c]=kept[(ulong)slot*3*N3+c]; }}
kernel void largest(global const real *x, global int *flag) {{ int c=get_global_id(0); if(c<3*N3) atomic_max(flag, as_int((float)fabs(x[c]))); }}
"""


def lanczos(sim, p0, B, rounds):
    """<B, M B>, and the two diagonals of K in the basis that M^-1 K builds up from B, kept orthogonal under M."""
    g = HeavyGPU(sim, rounds=0)
    b, q, n3 = g.buffers, g.queue, g.n3
    program = g.ctx.get_program(f"spectrum {g.head}", g.head+g.source+SOURCE, "float64")
    b |= {"kept": g.ctx.empty(12*n3*(rounds+1)), "out": g.ctx.empty(8*GROUPS*BATCH), "share": g.ctx.empty(8*BATCH)}
    own = lambda name, *args, **more: g.run(name, *args, program=program, items=3*n3, **more)
    g.load(p0, B)
    top = g.highest()       # leaves G of the settled field in place
    g.tune(top, 1e-10)
    plan = g.plan

    def write(*x):
        b["share"].write(q, np.pad(np.array(x, float), (0, BATCH-len(x))))

    def dots(x, y, first=0, slots=0):
        g.run("against", x, y, "kept", first, slots, "out", program=program, items=GROUPS*ITEMS, local=ITEMS)
        return b["out"].read(q, np.empty((GROUPS, BATCH))).sum(0)

    def momentum(x, out):
        g.run("curlB", x, "v")
        g.run("weigh", "v", "G", "w")
        g.run("turning", "v", "w", "G", "s")
        g.run("momentum", x, "s", out)

    def pull():
        """curl of the change in the restoring field when the pairs line up a little at the rate curl B."""
        g.run("curlB", "B", "v")
        b["flag"].write(q, np.zeros(1, np.int32))
        own("largest", "v", "flag")
        e = 1e-5/float(b["flag"].read(q, np.zeros(1, np.int32)).view(np.float32)[0])
        for s, out in ((e, "ps"), (-e, "pt")):
            write(s)
            own("tilted", "p", "v", "share", "Pis")
            g.run("align", "Pis", "F", "pull", "D", "flag")
            g.run("force", "Pis", "F", out)
        write(1/(2*e))
        own("slant", "ps", "pt", "share", "r")
        g.run("curlE", "r", "Pit")

    def solve():
        """M B = Pit"""
        g.solve("Pit")
        for step in plan:
            g.run("curlB", "B", "v")
            g.run("weigh", "v", "G", "w")
            g.run("turning", "v", "w", "G", "s")
            g.run("residual", "Pit", "B", "s", "r")
            g.solve("r", step)

    b["B"].write(q, torch.stack(list(B)).numpy())
    momentum("B", "Pis")
    size = float(dots("B", "Pis")[0])
    write(1/math.sqrt(size))
    own("keep", "B", "kept", 0, "share")
    main, side = [], []
    for k in range(rounds):
        own("bring", "kept", k, "B")
        pull()
        solve()
        for again in range(2):
            momentum("B", "Pis")
            shares = np.concatenate([dots("Pis", "Pis", i, min(BATCH, k+1-i))[:min(BATCH, k+1-i)] for i in range(0, k+1, BATCH)])
            if not again:
                main.append(float(shares[k]))
            for i in range(0, k+1, BATCH):
                part = shares[i:i+BATCH]
                write(*part)
                own("without", "B", "kept", i, len(part), "share")
        momentum("B", "Pis")
        side.append(math.sqrt(float(dots("B", "Pis")[0])))
        write(1/side[-1])
        own("keep", "B", "kept", k+1, "share")
    return size, main, side

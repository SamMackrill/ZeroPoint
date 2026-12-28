"""Record light held in an aether where the pairs carry the whole field.

    python -m sim.williamson_fleming.full_aether_runs [--reuse] [--only hold push/] [--pack]
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import os
from pathlib import Path

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa

ROOT = Path(__file__).resolve().parent
CACHE = ROOT/"__pycache__"/"full_aether"
OUT = ROOT/"output"/"full_aether.json"


def cases():
    for n in (48, 64, 96):
        yield f"hold/{n}", fa.Run(n=n)
    yield "hold/half", fa.Run(step=.5)
    yield "hold/wide", fa.Run(n=84, length=2.625)
    yield "hold/bare", fa.Run(bare=True)
    yield "hold/plain", fa.Run(law="plain")
    yield "hold/soft", fa.Run(law="soft")
    yield "hold/notorque", fa.Run(torque=False)
    yield "hold/rotor", fa.Run(law="rotor")
    yield "hold/barrier", fa.Run(law="barrier")
    yield "hold/barrierfaint", fa.Run(law="barrier", amplitude=.004)
    yield "hold/barrierfine", fa.Run(law="barrier", n=96)
    yield "hold/still", fa.Run(m=0)
    yield "hold/two", fa.Run(l=2, m=2, n=96)
    yield "hold/short", fa.Run(reach=.03, n=96)
    for a in (.05, .1, .2, .3):
        yield f"loud/{a}", fa.Run(amplitude=a)
    for a in (.1, .3):
        yield f"loud/{a}fine", fa.Run(amplitude=a, n=96)
    for a in (.5, .8):
        yield f"free/{a}", fa.Run(amplitude=a, bare=True)
    yield "free/0.8fine", fa.Run(amplitude=.8, bare=True, n=96)
    # A law whose energy grows without limit, so no pair can pass full alignment.
    for a in (.1, .3):
        yield f"loud/{a}barrier", fa.Run(amplitude=a, law="barrier", step=.5)
    yield "free/0.8barrier", fa.Run(amplitude=.8, bare=True, law="barrier", step=.5)
    long = dict(periods=400., every=4.)
    yield "push/none", fa.Run(**long)
    yield "push/64", fa.Run(noise=.3, **long)
    yield "push/96", fa.Run(noise=.3, n=96, **long)
    yield "push/seed2", fa.Run(noise=.3, seed=2, **long)
    yield "push/loud", fa.Run(noise=.3, amplitude=.1, **long)
    yield "push/loudfine", fa.Run(noise=.3, amplitude=.1, n=96, **long)


def save(file, data, nan=False):
    """Write JSON in one move, so an interruption cannot spoil the file already there. Each process has its own draft. A run kept only for us may hold numbers that JSON has no name for (`nan`)."""
    part = file.with_name(f"{file.stem}.{os.getpid()}.part")
    part.write_text(json.dumps(data, separators=(",", ":"), allow_nan=nan)+"\n", encoding="utf-8", newline="\n")
    part.replace(file)


def path(name):
    return CACHE/f"{name.replace('/', '_')}.json"


def work(name, run, threads):
    torch.set_num_threads(threads)
    r = fa.simulate(run)
    save(path(name), r)
    return r


def table():
    """Trapped frequencies for each alignment law and reach, from the radial problem."""
    out = []
    for reach in (.02, .03, .06, .1):
        for law in fa.LAWS:
            m = fa.mode(law, a=reach)
            out.append(dict(reach=reach, law=law, top=fa.band_top(reach), f=m and m.f, half=m and m.half,
                            magnetic=m and m.magnetic, count=m.count if m else 0))
    return out


def electron():
    """Every scanned trap whose pattern turns within 25% of c at its peak, as Fleming's electron would."""
    out = []
    for law in ("share", "barrier"):
        for align in (.2, .35, .5, .9):
            for reach in (.01, .03, .06, .12):
                for width in (.02, .03, .05, .08):
                    e = fa.electron_test(reach, width, law, align)
                    if e and .8 < e["crest"] < 1.25:
                        out.append(dict(law=law, align=align, **{k: float(f"{v:.5g}") for k, v in e.items()}))
    return out


def pack():
    shells = []
    for l in (1, 2):
        m = fa.mode(l=l)
        keep = m.r <= .8
        shells.append(dict(l=l, f=m.f, half=m.half, peak=m.peak, magnetic=m.magnetic, count=m.count,
                           r=np.round(m.r[keep], 5).tolist(), p=np.round(m.p[keep], 5).tolist(),
                           p0=np.round(m.p0[keep], 5).tolist()))
    k = np.linspace(0, 60, 121)
    band = [dict(k=float(a), f=float(fa.W0/2/np.pi*a/np.sqrt(fa.W0**2+a*a+(.06*a*a)**2)),
                 bare=float(fa.W0/2/np.pi*a/np.sqrt(fa.W0**2+a*a))) for a in k]
    runs = {name: {"failed": None, **json.loads(path(name).read_text(encoding="utf-8"))} for name, _ in cases()}
    stale = [name for name, run in cases() if runs[name]["config"] != json.loads(json.dumps(run.__dict__))]
    if stale:
        raise SystemExit(f"Not packed. These recordings used other settings: {', '.join(stale)}")
    save(OUT, dict(columns=fa.COLUMNS, top=fa.band_top(.06), shells=shells, band=band, table=table(), electron=electron(), runs=runs))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true", help="keep finished runs with the same settings")
    parser.add_argument("--only", nargs="+", help="run names or prefixes; does not pack")
    parser.add_argument("--pack", action="store_true", help="only rebuild the archive")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name, run in cases():
        if args.pack or (args.only and not any(name.startswith(q) for q in args.only)):
            continue
        if args.reuse and path(name).exists() and \
                json.loads(path(name).read_text(encoding="utf-8"))["config"] == json.loads(json.dumps(run.__dict__)):
            continue
        jobs.append((name, run))
    jobs.sort(key=lambda j: -j[1].periods*j[1].n**3/j[1].step)
    threads = max(1, (torch.get_num_threads()-1)//args.workers)
    broken = []
    with ProcessPoolExecutor(args.workers) as pool:
        waiting = {pool.submit(work, name, run, threads): name for name, run in jobs}
        for done in as_completed(waiting):
            try:
                r = done.result()
            except ValueError as error:
                print(f"{waiting[done]:16s} FAILED: {error}", flush=True)
                broken.append(waiting[done])
                continue
            a, z = r["rows"][0], r["rows"][-1]
            print(f"{waiting[done]:16s} energy {z[1]/a[1]:.5f} core {z[2]/a[1]:.5f} wave {z[3]:.4f} "
                  f"onward {z[4]:.4f} peak {z[5]:.4f} {r['seconds']:.0f}s failed {r['failed']}", flush=True)
    if broken:      # their cached files, if any, are from an earlier attempt
        raise SystemExit(f"Not packed. These runs gave no result: {', '.join(sorted(broken))}")
    if not args.only:
        pack()


if __name__ == "__main__":
    main()

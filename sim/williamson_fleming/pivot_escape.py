"""Follow the nonlinear collision and matched one-pulse controls to 128 T0.

Continue from the same launch, without changing the equations or resetting
the dipoles. Compare the 24 T0 overlap against pivot_paths. The two later
spectral windows use exactly the same physical crop and wavelength cut.
"""
from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, replace
import gzip
import json
import time

import numpy as np
import torch

from sim.williamson_fleming import collisions as c, pivot, pivot_modes as modes, pivot_paths as late

CACHE = c.CACHE.parent / "pivot_escape"
OUT = c.OUT.with_name("pivot_escape.json")
GRIDS = (64, 128, 160, 192)  # coarse control and three finest fixed-box grids
WALL_GRID = 128  # compare the absorber at matching physical cell spacing
TIMES = np.arange(24., 129., 2.)
ENDS = (24, 56, 128)
COLUMNS = ("t", "region", "em", "dipoles", "pivot", "weaker", "gap", "inner")
SPECTRUM = (*modes.COLUMNS, "kinetic_gradient", "electric", "electric_gradient", "magnetic", "pivot")
FLOOR = 1.e-7  # fixed log colour scale in units of launch energy per projected tile


def trials(grids=None, *, wider=False):
    for n in (GRIDS if grids is None else grids):
        # In a wall control n names the original spacing. The actual mesh
        # and box both grow by 3/2, so the observation cube stays fixed.
        trial = late.Trial(3*n//2, length=6.48) if wider else late.Trial(n)
        for enabled in (True, False):
            for name in ("same", "opposite", "single"):
                packet = "forward" if name == "single" else "both"
                cfg = trial.config(name != "opposite", packet)
                key = f"{n}_{'on' if enabled else 'off'}_{name}"
                yield key, replace(cfg, periods=float(TIMES[-1])), enabled


def overlap(n, bins):
    """Fraction of each original cell in every display bin (e.g. 80 to 32)."""
    left = np.arange(n)
    cut = np.linspace(0., n, bins+1)[:, None]
    return np.diff(np.clip(cut-left, 0., 1.), axis=0)


def project(energy, weights):
    """Integrate cell energies along y. Display +x upwards and +z to the right."""
    return (weights @ energy.sum(axis=1) @ weights.T)[::-1]


def encode(images):
    """Log scale shared by every frame, mesh, helicity and control."""
    scale = np.log1p(1/FLOOR)
    q = np.rint(255*np.log1p(images/FLOOR)/scale)
    if not (np.isfinite(q).all() and q.min() >= 0 and q.max() <= 255):
        raise ValueError("Invalid projected energy")
    raw = gzip.compress(q.astype(np.uint8).tobytes(), compresslevel=6, mtime=0)
    return base64.b64encode(raw).decode("ascii")


def measure(cfg, enabled, *, progress=None):
    h = cfg.box_length/cfg.n
    sl = c.region(cfg)
    width = sl.stop-sl.start
    middle = (slice(width//4, -width//4),)*3
    weights = overlap(width, c.SIDE)
    # Store every kinetic sample. Times are solver times, not rounded labels.
    windows = {t+end-modes.TIMES[-1]: j for j, end in enumerate(ENDS) for t in modes.TIMES}
    events = sorted(set(TIMES) | set(windows))
    spectrum = [[] for _ in ENDS]
    images, rows = [], []
    count = 0

    def read(t, fields):
        nonlocal count
        target = events[count]
        count += 1
        if target in windows:
            g = cfg.g_coupling()
            spectrum[windows[target]].append([
                t, *modes.kinetic(fields.v, sl, h, g),
                modes.gradient_energy(fields.v, sl, h, 1/g),
                modes.vector_energy(fields.E, sl, h, cfg.share),
                modes.gradient_energy(fields.E, sl, h, cfg.share),
                modes.vector_energy(fields.B, sl, h, 1., faces=True),
                .5*h**3*pivot.cells(pivot.vertex_cube(fields, sl)**2).sum() if enabled else 0.,
            ])
        if target not in TIMES:
            return
        em, dipoles = c.energy_maps(cfg, fields, sl)
        energy = em+dipoles
        up = 0.
        if enabled:
            u = .5*pivot.cells(pivot.vertex_cube(fields, sl)**2)
            up = u.sum()
            energy += u
        _, boxes = late.paths.centres(energy, h, c.WINDOW)
        dv = h**3
        rows.append([t, energy.sum()*dv, em.sum()*dv, dipoles.sum()*dv, up*dv,
                     boxes["weaker"], boxes["gap"], energy[middle].sum()*dv])
        images.append(project(energy, weights)*dv)
        # Use existing readbacks so progress reporting adds no solver steps
        # or extra 3D transfers. The last sample still needs its energy audit.
        if progress is not None and target % 24 == 0 and target < cfg.periods:
            progress(target)

    audit = pivot.evolve(cfg, events, read, enabled=enabled)
    table = np.asarray(rows)
    power = np.asarray(spectrum)
    if (count != len(events) or table.shape != (len(TIMES), len(COLUMNS))
            or power.shape != (len(ENDS), len(modes.TIMES), len(SPECTRUM))
            or not np.isfinite(table).all() or not np.isfinite(power).all()):
        raise ValueError("Incomplete extended run")
    table[:, 1:6] /= audit["U0"]
    table[:, 7] /= audit["U0"]
    power[:, :, 1:] /= audit["U0"]
    movie = encode(np.array(images)/audit["U0"])
    return dict(config=asdict(cfg), enabled=enabled, audit=audit, rows=table.tolist(),
                spectrum=power.tolist(), movie=movie)


def probe_table(run):
    """Fractions of launch energy, using the same bands as the offline lab."""
    for end, samples in zip(ENDS, run["spectrum"], strict=True):
        window = np.array(samples)
        dt = np.diff(window[:, 0])
        avg = .5 * (window[:-1]+window[1:]).T @ dt / dt.sum()
        band = dict(zip(SPECTRUM, avg, strict=True))
        row = dict(zip(COLUMNS, run["rows"][TIMES.tolist().index(end)], strict=True))
        yield (row["t"], row["region"], row["inner"], band["kinetic"]-band["short"],
               band["short"], band["magnetic"])


def record(batch, directory, args, *, report=False):
    directory.mkdir(exist_ok=True, parents=True)
    runs = {}
    for key, cfg, enabled in batch:
        if args.only and key not in args.only:
            continue
        path = directory/f"{key}.json"
        if not args.pack and not (args.reuse and path.exists()):
            print(f"Recording {key} through {cfg.periods:g} T0", flush=True)
            start = time.perf_counter()

            def progress(t):
                print(f"  {key} at {t:g}/{cfg.periods:g} T0 ({time.perf_counter()-start:.0f}s)", flush=True)

            data = measure(cfg, enabled, progress=progress)
            c.save(path, data)
            print(f"{key} region {data['rows'][0][1]:.7g} -> {data['rows'][-1][1]:.7g}, "
                  f"error {data['audit']['error']:.3g}, {time.perf_counter()-start:.2f}s", flush=True)
        data = json.loads(path.read_text(encoding="utf8"))
        if (data["config"] != asdict(cfg) or data["enabled"] != enabled
                or len(data["spectrum"]) != len(ENDS) or len(data["rows"]) != len(TIMES)
                or len(data["spectrum"][0][0]) != len(SPECTRUM)):
            raise ValueError(f"Stale extended run {key}")
        runs[key] = data
        if report:
            print(f"{key} on {cfg.n}^3, box {cfg.box_length:g}. Percent of launch energy.")
            print("   t/T0      cube     inner     K_long   K_short  magnetic")
            for t, *values in probe_table(data):
                print(f"{t:8.4f} " + " ".join(f"{100*v:9.5f}" for v in values))
    return runs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    extra = parser.add_mutually_exclusive_group()
    extra.add_argument("--probe-grid", type=int, metavar="N",
                       help="Test one N-cubed grid in a separate local cache")
    extra.add_argument("--wider-grid", type=int, metavar="N",
                       help="Keep the N-cubed spacing and enlarge the box and mesh by 3/2")
    parser.add_argument("--only", nargs="+", metavar="RUN",
                        help="Run keys N_{on,off}_{same,opposite,single}, e.g. 192_on_same")
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--pack", action="store_true")
    args = parser.parse_args(argv)
    wider = args.wider_grid is not None
    n = args.wider_grid if wider else args.probe_grid
    if n is not None and (n <= 32 or n % 8):
        parser.error("N must be a multiple of 8 greater than 32 to fit the cube, windows and halo")
    batch = list(trials(None if n is None else (n,), wider=wider))
    if args.only and set(args.only)-{key for key, _, _ in batch}:
        parser.error("Available runs: "+", ".join(key for key, _, _ in batch))
    torch.set_num_threads(1)
    directory = CACHE
    if n is not None:
        directory = CACHE/(("wider_" if wider else "probe_")+str(n))
        print(f"Local comparison only. Recordings in {directory}", flush=True)
    runs = record(batch, directory, args, report=n is not None)
    if n is None and not args.only:
        # The matching-helicity wall control has different box dimensions.
        # Keep it out of the fixed-box refinement series and its CSV.
        controls = (case for case in trials((WALL_GRID,), wider=True) if case[0].endswith("_same"))
        wider = record(controls, CACHE/f"wider_{WALL_GRID}", args)
        OUT.parent.mkdir(exist_ok=True)
        c.save(OUT, dict(columns=COLUMNS, times=TIMES.tolist(), grids=GRIDS, ends=ENDS,
                         spectrum_columns=SPECTRUM, cutoff=modes.CUTOFF, size=c.SIDE,
                         floor=FLOOR, runs=runs, wall_grid=WALL_GRID, wider=wider))


if __name__ == "__main__":
    main()

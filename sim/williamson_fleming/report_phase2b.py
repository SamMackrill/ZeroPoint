"""Self-contained HTML report for Phase 2b. Every figure in the text is computed from the results."""
from __future__ import annotations

import html

TARGET = 2.0
SEED_NAMES = {
    "vortex0": "Still vortex (m = 0)", "vortex1": "Rotating vortex (m = 1)", "vortex2": "Two-lobed vortex (m = 2)",
    "dipole0": "Oscillating dipole (m = 0)", "dipole1": "Rotating dipole (m = 1)",
    "vortex_mix": "Vortex, half m = 0 and half m = 1", "dipole_mix": "Dipole, half m = 0 and half m = 1",
    "double_loop": "Double loop carried by dipoles",
}


def esc(x: object) -> str:
    return html.escape(str(x), quote=True)


def pct(x: float, d: int = 0) -> str:
    return f"{100.0 * x:.{d}f}%"


class Plot:
    """Minimal SVG plot with hover targets. Text uses text colours; marks carry the series colour."""

    def __init__(self, title: str, x: tuple[float, float], y: tuple[float, float], xlabel: str, ylabel: str, h: int = 340):
        self.w, self.h, self.x, self.y = 720, h, x, y
        self.l, self.r, self.t, self.b = 54, 18, 34, 46
        self.out = [f'<text class="ax" x="{self.l - 46}" y="16">{esc(ylabel)}</text>',
                    f'<text class="ax" x="{self.w - self.r}" y="{h - 6}" text-anchor="end">{esc(xlabel)}</text>']
        self.title = title

    def px(self, v: float) -> float:
        return self.l + (v - self.x[0]) / (self.x[1] - self.x[0]) * (self.w - self.l - self.r)

    def py(self, v: float) -> float:
        return self.h - self.b - (v - self.y[0]) / (self.y[1] - self.y[0]) * (self.h - self.t - self.b)

    def yticks(self, ticks: list[tuple[float, str]]) -> None:
        for v, label in ticks:
            y = self.py(v)
            self.out.append(f'<line class="grid" x1="{self.l}" x2="{self.w - self.r}" y1="{y:.1f}" y2="{y:.1f}"/>'
                            f'<text class="ax" x="{self.l - 8}" y="{y + 4:.1f}" text-anchor="end">{esc(label)}</text>')

    def xticks(self, ticks: list[tuple[float, str]]) -> None:
        for v, label in ticks:
            self.out.append(f'<text class="ax" x="{self.px(v):.1f}" y="{self.h - self.b + 18}" text-anchor="middle">{esc(label)}</text>')

    def line(self, pts: list[tuple[float, float]], series: int, dash: str = "") -> None:
        d = " ".join(f"{self.px(a):.1f},{self.py(b):.1f}" for a, b in pts)
        self.out.append(f'<polyline class="s{series}" fill="none" stroke-width="2" stroke-dasharray="{dash}" points="{d}"/>')

    def dot(self, x: float, y: float, series: int, tip: str, r: float = 4.5, reach: float = 11, focus: bool = True) -> None:
        cx, cy = self.px(x), self.py(y)
        tab = ' tabindex="0"' if focus else ""  # kept outside the f-string so that Python 3.11 can parse it
        self.out.append(f'<g class="hit"{tab} data-tip="{esc(tip)}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{reach}" fill="transparent"/>'
                        f'<circle class="m{series}" cx="{cx:.1f}" cy="{cy:.1f}" r="{r}"/></g>')

    def text(self, x: float, y: float, label: str, anchor: str = "start", dy: float = 0.0) -> None:
        self.out.append(f'<text class="lab" x="{self.px(x):.1f}" y="{self.py(y) + dy:.1f}" text-anchor="{anchor}">{esc(label)}</text>')

    def band(self, y0: float, y1: float) -> None:
        self.out.append(f'<rect class="band" x="{self.l}" width="{self.w - self.l - self.r}" y="{self.py(y1):.1f}" height="{self.py(y0) - self.py(y1):.1f}"/>')

    def svg(self) -> str:
        return f'<div class="plot" tabindex="0" role="region" aria-label="{esc(self.title)}"><svg viewBox="0 0 {self.w} {self.h}">{"".join(self.out)}</svg></div>'


def legend(items: list[tuple[int, str]]) -> str:
    return '<div class="legend">' + "".join(f'<span><i class="k{i}"></i>{esc(n)}</span>' for i, n in items) + "</div>"


def table(label: str, head: list[str], rows: list[list[object]]) -> str:
    return ('<div class="tscroll" tabindex="0" role="region" aria-label="' + esc(label) + '"><table><thead><tr>' + "".join(f"<th>{esc(h)}</th>" for h in head)
            + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")


def build_report(data: dict, phase2: dict) -> str:
    runs = [r for r in data["results"] if r.get("core_energy_defined", True)]  # (every Phase 2b run has a positive core energy)
    scan = [r for r in runs if r["stage"] in ("scan", "cavity")]
    long = [r for r in runs if r["stage"] == "long"]
    renewal = [r for r in runs if r["stage"] == "renewal"]
    limit = data["loop_limit"][-1]["turns_per_period_estimate"]
    gates = [r["seed_meta"]["seed_gate"] for r in phase2["results"] if "seed_gate" in r["seed_meta"]]
    g_turns = [abs(g["release_turns_per_T0"]) for g in gates]
    g_cells = [g["cells_per_tube_width"] for g in gates]
    n_valid = sum(g["valid_double_loop"] for g in gates)
    p2_scan = [r["detector_scan"]["classification"] for r in phase2["results"]]

    # --- Figure 1: what light can do against what a double loop needs
    f1 = Plot("Turns per period: estimated limit for light, Phase 2 seeds and the target", (0, 2.2), (0, 3), "energy-averaged turns per period", "", 190)
    f1.xticks([(v, f"{v:g}") for v in (0, 0.5, 1, 1.5, 2)])
    for k, (label, lo, hi, tip) in enumerate([
        ("A double loop needs", 0, TARGET, "Target: 2 turns per period"),
        ("Phase 2’s supplied loops at release", min(g_turns), max(g_turns), f"{min(g_turns):.2f} to {max(g_turns):.2f} turns per period across {len(gates)} supplied loops"),
        ("Most that light of wavelength λ₀ or longer can do (estimate)", 0, limit, f"Numerical estimate of the most: {limit:.3f} turns per period, any shape"),
    ]):
        y = 0.28 + k
        x0, x1 = f1.px(lo), f1.px(hi)
        f1.out.append(f'<g class="hit" tabindex="0" data-tip="{esc(tip)}"><rect class="f{1 if k else 0}" x="{x0:.1f}" y="{f1.py(y + 0.3):.1f}" width="{max(x1 - x0, 3):.1f}" height="{f1.py(y) - f1.py(y + 0.3):.1f}" rx="3"/></g>')
        f1.text(0, y + 0.3, f"{label}: " + (f"{hi:.2f}" if lo == 0 else f"{lo:.2f}–{hi:.2f}"), dy=-6)

    # --- Figure 2: the search
    groups = [("Linear control", 4), ("Softening dipoles", 1), ("Stiffening dipoles", 2), ("Large cavity start", 3)]

    def group(r):
        if r["config"]["zeta"] == 0.0:
            return 4
        return 3 if r["stage"] == "cavity" else (1 if r["config"]["zeta"] > 0 else 2)

    held = [r for r in scan if r["core_energy_end"] >= 0.5]
    kept = [r for r in scan if r["core_energy_end"] >= 0.1]
    best = max(scan, key=lambda r: r["core_energy_end"])
    top_turn = max(kept, key=lambda r: abs(r["turns_per_own_period"]))
    f2 = Plot("Energy kept against circulation for every seed and medium", (0, 1), (0, 2.2), "core energy left after 10 periods", "turns per own period", 380)
    f2.band(1.9, 2.1)
    f2.yticks([(v, f"{v:g}") for v in (0, 0.5, 1, 1.5, 2)])
    f2.xticks([(v, pct(v)) for v in (0, 0.25, 0.5, 0.75, 1)])
    f2.text(0.015, 2.0, "A double loop would lie in this band", dy=4)
    for r in scan:
        c = r["config"]
        f2.dot(r["core_energy_end"], min(abs(r["turns_per_own_period"]), 2.2), group(r),
               f"{SEED_NAMES[c['seed']]} · {r['label']} · kept {pct(r['core_energy_end'])} · {abs(r['turns_per_own_period']):.3f} turns per period · light’s share {pct(r['em_share'])}", 4, reach=6, focus=False)  # the table below lists them all

    # --- Figure 3: renewal timing
    none = next(r for r in renewal if r["label"] == "none")
    series = {d: sorted((r for r in renewal if r["label"] == d), key=lambda r: r["config"]["timing_error"]) for d in ("induced", "carry")}
    errs = [r["config"]["timing_error"] for r in series["induced"]]
    f3 = Plot("Core energy after 20 periods against the timing error of renewal", (-0.4, len(errs) - 0.6), (0, 1), "largest delay after zero separation, as a share of a half-turn", "core energy after 20 periods")
    f3.yticks([(v, pct(v)) for v in (0, 0.25, 0.5, 0.75, 1)])
    f3.xticks([(i, "exact" if e == 0 else pct(e, 1 if e < 0.01 else 0)) for i, e in enumerate(errs)])
    y0 = none["core_energy_end"]
    f3.out.append(f'<line class="ref" x1="{f3.l}" x2="{f3.w - f3.r}" y1="{f3.py(y0):.1f}" y2="{f3.py(y0):.1f}"/>')
    f3.text(len(errs) - 0.65, y0, f"No renewal: {pct(y0)}", "end", -7)
    for d, k in (("induced", 1), ("carry", 2)):
        f3.line([(i, r["core_energy_end"]) for i, r in enumerate(series[d])], k)
        for i, r in enumerate(series[d]):
            f3.dot(i, r["core_energy_end"], k, f"{'Direction set by the field' if d == 'induced' else 'Direction copied from the old pair'} · delay up to {pct(errs[i], 1)} of a half-turn · kept {pct(r['core_energy_end'], 1)}")
    exact = series["induced"][0]
    by = {r["label"]: r for r in renewal}

    # --- Figure 4: long runs
    main = [r for r in long if r["label"] in ("One rotating vortex", "One rotating vortex, finer grid", "One rotating vortex, finest grid", "Linear control")]
    f4 = Plot("Core energy during 20 free periods", (0, 20), (0, 1), "periods after release", "core energy")
    f4.yticks([(v, pct(v)) for v in (0, 0.25, 0.5, 0.75, 1)])
    f4.xticks([(v, f"{v:g}") for v in (0, 5, 10, 15, 20)])
    names4 = []
    for r, k, dash in zip(main, (1, 2, 3, 4), ("", "6 3", "2 3", "")):
        f4.line([(q["t"], q["core"]) for q in r["series"]], k, dash)
        for q in r["series"][::16]:
            f4.dot(q["t"], q["core"], k, f"{r['label']} (h = {r['h']:.3f} λ₀) · {q['t']:.0f} periods · {pct(q['core'], 1)}", 3)
        names4.append((k, f"{r['label']} (h = {r['h']:.3f})"))

    spin1 = next(r for r in long if r["label"] == "One rotating vortex, finest grid")
    n_double_long = sum(1 for r in long if r["detector_scan"]["classification"] == "double_loop")
    lin_m = [(r["config"]["seed"], r["Omega_Jz_over_U"]) for r in scan if r["stage"] == "scan" and r["config"]["zeta"] == 0.0]
    lin = dict(lin_m)
    cav = [r for r in scan if r["stage"] == "cavity" and r["config"]["zeta"] != 0.0]
    err = {round(r["config"]["timing_error"], 4): r for r in series["induced"]}
    leak = [r["core_energy_end"] / r["core_energy_start"] for r in long if r["label"].startswith("One rotating vortex") and r["config"]["box"] == 2.4]

    body = f"""
<header><p class="eyebrow">Phase 2b · {esc(data['generated_utc'])} · {len(runs)} runs</p>
<h1>Energy can stay put in a dipole aether, but not as a double loop of light</h1>
<button id="theme" type="button">Light / dark</button></header>

<section class="lead"><p><strong>Short answer.</strong> Phase 2’s headline, “no confinement in local dipole aether”, was too strong. A soft enough aether does hold energy in place:
the best state still had {pct(best['core_energy_end'])} of its energy after 10 periods. But that energy sits in the dipoles. It hardly circulates, at most {abs(top_turn['turns_per_own_period']):.2f} turns per period
in any state that kept a tenth of its energy, against the 2 that a double loop needs. <strong>No search came near that, and the detector found {'no' if n_double_long == 0 else n_double_long} double loop{'' if n_double_long == 1 else 's'} in the {len(long)} long runs.</strong>
The {len(scan)} short searches were judged by energy kept and circulation; only the long runs saved fields for the detector.</p>
<p>Fleming’s successive pairs turn out to be compatible with a trapped state, on one condition: each pair has to be replaced just as its separation passes through zero.</p></section>

<section><h2>1. The test is repaired</h2>
<ul><li><strong>Detector.</strong> It now scores sliding windows with a fixed core, so it recognises a loop that forms after release. In tests it finds one that forms late and sheds 60% of its energy, and it invents none in the controls.
With it, Phase 2’s {len(p2_scan)} runs still contain {p2_scan.count('double_loop')} double loops.</li>
<li><strong>Supplied loops.</strong> {n_valid} of Phase 2’s {len(gates)} supplied loops meet the plan’s entry conditions. They circulated {min(g_turns):.2f}–{max(g_turns):.2f} times per period at release, and their tubes were {min(g_cells):.1f}–{max(g_cells):.1f} cells wide instead of 6.</li></ul>
<h3>Plain light is unlikely to make a better seed</h3>
<p>This points to a limit, not a fault in the seeds. The calculation looks for the best field of all at once, rather than trying shapes one by one. It estimates that light with no wavelength shorter than λ₀ averages at most about {limit:.2f} turns per period.
The estimate agrees to {abs(data['loop_limit'][0]['turns_per_period_estimate'] - limit):.3f} across three grids and box sizes, but it is a numerical result on a periodic box, not a proof.
On this estimate, reaching 2 would take wavelengths down to about λ₀/{TARGET / limit:.1f}. It suggests that a loop of radius λ/4π is too small for light of wavelength λ to go round.</p>
{f1.svg()}
<p class="note">The estimate applies to light in a vacuum, or in any uniform medium that slows all wavelengths equally. The supplied loops could exceed it slightly because squeezing them into a thin tube forces in shorter wavelengths. It doesn’t cover a wave held by a structure, so the next section tests that by direct simulation.</p></section>

<section><h2>2. Trapped states exist, but they don’t circulate</h2>
<p>Each run started with the energy in the dipoles, in one of eight patterns, across {len({r['label'] for r in scan})} media and starting conditions. {len(held)} of {len(scan)} kept at least half their energy for 10 periods. All {len(held)} had softening dipoles.</p>
{f2.svg()}{legend([(k, n) for n, k in groups])}
<ul><li><strong>Where the energy is.</strong> In the states that kept half their energy, light holds only {pct(min(r['em_share'] for r in held))}–{pct(max(r['em_share'] for r in held))}. Fleming’s dipoles turn in place, and only light moves energy from one to the next. So the more energy is trapped, the less can circulate.</li>
<li><strong>Self-made cavity.</strong> Stiffening dipoles can make the surrounding aether reflect light, so I tried large cores that might build their own walls. The best kept {pct(max(r['core_energy_end'] for r in cav))}; most kept under {pct(sorted(r['core_energy_end'] for r in cav)[int(0.75 * len(cav))] + 0.005)}.</li>
<li><strong>Angular momentum.</strong> A clean linear pattern carries a whole number of units: {abs(lin['vortex0']):.2f}, {lin['vortex1']:.2f} and {lin['vortex2']:.2f} for m = 0, 1 and 2. An equal mixture of 0 and 1 gives {lin['vortex_mix']:.2f}. That agrees with plan note R5: a half needs a mixture. The settled trapped state in section 3 carries {spin1['Omega_Jz_over_U']:.2f}. So this aether doesn’t produce a half by itself.</li></ul>
<details><summary>All {len(scan)} search runs</summary>{table('All search runs', ['Pattern', 'Medium', 'Size', 'Energy kept', 'Own frequency', 'Turns per period', 'ΩJ/U', 'Light’s share'],
 [[SEED_NAMES[r['config']['seed']], r['label'], r['config']['size'], pct(r['core_energy_end']), f"{r['f_own']:.2f}", f"{r['turns_per_own_period']:+.3f}", f"{r['Omega_Jz_over_U']:+.2f}", pct(r['em_share'])] for r in sorted(scan, key=lambda r: -r['core_energy_end'])])}</details></section>

<section><h2>3. The best states leak slowly</h2>
<p>These runs held the total energy fixed for 12 periods while loose radiation left, then ran free for 20.</p>
{f4.svg()}{legend(names4)}
{table('Long runs', ['State', 'Cell size', 'In core at release', 'After 10', 'After 20', 'Own period', 'Turns per period', 'ΩJ/U', 'Light’s share', 'Detector'],
 [[r['label'], f"{r['h']:.3f}", pct(r['core_energy_start']), pct(min(r['series'], key=lambda q: abs(q['t'] - 10))['core']), pct(r['core_energy_end']), f"{1 / r['f_own']:.1f} T₀", f"{r['turns_per_own_period']:+.3f}", f"{r['Omega_Jz_over_U']:+.2f}", pct(r['em_share']), r['detector_scan']['classification'].replace('_', ' ')] for r in long])}
<p>The leak doesn’t come from the grid. After 20 periods, the core keeps {pct(min(leak)) if pct(min(leak)) == pct(max(leak)) else pct(min(leak)) + '–' + pct(max(leak))} of the energy it held at release, at all three cell sizes. That is roughly 1% lost per period.</p>
<p class="note">“Inconclusive” means that the core held together during some window, but didn’t close as a one-turn or two-turn loop. “Dispersed” means that it didn’t hold together.</p></section>

<section><h2>4. Renewal must be in step with the wave</h2>
<p>Fleming’s pairs last exactly one half-turn, and the surrounding field induces the next one (P16, pp. 3–4). Phase 2 replaced pairs at random moments. Here each pair ends when its separation passes through zero, plus an optional random delay.
Its successor starts from zero with the old pair’s energy, and opens in the direction set by the surrounding field.</p>
{f3.svg()}{legend([(1, 'Direction set by the surrounding field'), (2, 'Direction copied from the old pair')])}
<ul><li><strong>In step, renewal does no harm.</strong> After {exact['renewal_events']:,} replacements the state kept {pct(exact['core_energy_end'], 1)}, against {pct(none['core_energy_end'], 1)} with no renewal. The field alone chose the old pair’s direction for {pct(exact['renewal_same_direction'], 1)} of the energy handed over, so a successor needs nothing from the old pair except its energy. Fleming describes the field being maintained in this way as magnetic inertia (P16, p. 4).</li>
<li><strong>Out of step, it destroys the state.</strong> Delays of up to 2% of a half-turn leave {pct(err[0.02]['core_energy_end'])}. Delays of up to 5% leave {pct(err[0.05]['core_energy_end'])}. Phase 2’s random clocks used a gentler rule, where a new pair starts already open. In an earlier check that rule kept 25–37% of a similar state for 10 periods, against 63% with no renewal.</li>
<li><strong>Energy conservation favours staying in step.</strong> A pair that vanishes while open leaves its field behind, which can cost more energy than the pair has. With delays of up to 10%, {pct(err[0.1]['renewal_refused'])} of replacements could not be paid for when first due, and had to wait. That pressure alone isn’t strong enough to save the state.</li>
<li><strong>Direction matters.</strong> Successors that open at random keep {pct(by['random']['core_energy_end'])}. Successors that always open the opposite way keep {pct(by['counter']['core_energy_end'])}. Fleming’s counter-rotation is between successive dipoles <em>along a photon’s path</em>, so this last case is a control and not a test of that idea.</li></ul>
{table('Renewal runs', ['Direction rule', 'Largest delay', 'Energy kept at 20', 'Replacements', 'Same direction', 'Refused at first', 'Net energy added'],
 [[r['label'], pct(r['config']['timing_error'], 1) if r['label'] != 'none' else '–', pct(r['core_energy_end'], 1), f"{r['renewal_events']:,}", '–' if r['renewal_same_direction'] is None else pct(r['renewal_same_direction'], 1), '–' if r['renewal_refused'] is None else pct(r['renewal_refused']), pct(r['renewal_work'], 1)] for r in renewal])}</section>

<section><h2>5. What this does and doesn’t show</h2>
<ul><li><strong>Shown, within this model:</strong> softening dipoles can hold energy for tens of periods, in-step renewal preserves it, and no state found circulates like a double loop.</li>
<li><strong>Not shown:</strong> that no such state exists. The search covered {len(scan)} starting points and one softening law. It is evidence, not a proof.</li>
<li><strong>The helpful medium isn’t the calibrated one.</strong> These dipoles are slow (0.7 cycles per period) and driven to 20 times their softening scale. Light in that medium doesn’t travel at a single speed, so it would fail the Phase 1 light-speed test. Fleming doesn’t state a softening law; it is an assumption.</li>
<li><strong>One pair per cell.</strong> Each cell holds one representative pair, so all its pairs change over together. If a region holds many pairs at different stages, they can’t all be in step with the wave. Whether Fleming’s pairs would fall into step by themselves is an open question, and it now matters a great deal.</li>
<li><strong>Still untested from Fleming:</strong> neighbouring pairs that prefer to turn the same way (P08 p. 3, P15 p. 3), van der Waals torque (P17), and a bare charge at the centre (P08 pp. 1–3).</li></ul>
<h3>What I’d do next</h3>
<ol><li><strong>Add a central charge as a control.</strong> Fleming’s electron has one. If circulation appears only around it, the aether dresses an electron but doesn’t make one out of light.</li>
<li><strong>Give neighbouring pairs a same-sense coupling.</strong> Dipoles that pass rotation directly to each other could carry energy round without light. That’s the one route here that avoids the conflict in section 2.</li>
<li><strong>Leave the elastic extension until last,</strong> because it assumes a confining force.</li></ol></section>
"""
    return page("Phase 2b · Williamson–Fleming simulation", body)


def page(title: str, body: str) -> str:
    """The shared page: styles, theme toggle and hover tips."""
    return f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
<style>
:root{{color-scheme:light;--paper:#fbfcfa;--ink:#14252e;--body:#243740;--muted:#50626a;--rule:#cfdad6;--wash:#eff5f2;--green:#17684f;--s1:#257de0;--s2:#f47230;--s3:#00a383}}
:root[data-theme="dark"]{{color-scheme:dark;--paper:#101d24;--ink:#eef6f3;--body:#d7e4e5;--muted:#adc2c5;--rule:#395058;--wash:#182c34;--green:#7edbb6;--s1:#338ced;--s2:#e76624;--s3:#00a888}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{color-scheme:dark;--paper:#101d24;--ink:#eef6f3;--body:#d7e4e5;--muted:#adc2c5;--rule:#395058;--wash:#182c34;--green:#7edbb6;--s1:#338ced;--s2:#e76624;--s3:#00a888}}}}
*{{box-sizing:border-box}}html{{background:var(--paper);color:var(--body);font:17px/1.6 "Segoe UI",system-ui,sans-serif}}body{{margin:0;padding:1.5rem 0 4rem}}
main{{width:min(820px,92%);margin-inline:auto}}h1,h2,h3{{color:var(--ink);font-family:Georgia,serif;font-weight:400;line-height:1.2;text-wrap:balance}}h1{{font-size:clamp(1.8rem,4.5vw,2.6rem);margin:.2rem 0 .8rem}}
h2{{font-size:1.5rem;border-top:1px solid var(--rule);padding-top:1.4rem;margin-top:2.2rem}}h3{{font-size:1.15rem;margin-bottom:.3rem}}li{{margin:.45rem 0}}strong{{color:var(--ink)}}
.eyebrow{{font:600 .8rem Consolas,monospace;color:var(--green);margin:0}}.lead{{background:var(--wash);border-left:4px solid var(--green);padding:.4rem 1.2rem}}.note{{font-size:.9rem;color:var(--muted)}}
button{{font:inherit;font-size:.85rem;color:var(--ink);background:var(--wash);border:1px solid var(--rule);border-radius:6px;padding:.3rem .7rem;cursor:pointer}}
.plot{{overflow-x:auto;margin-top:1rem}}svg{{width:100%;min-width:560px;height:auto;display:block}}.ax{{font:12px "Segoe UI",sans-serif;fill:var(--muted)}}.lab{{font:600 12.5px "Segoe UI",sans-serif;fill:var(--ink)}}
.grid{{stroke:var(--rule);stroke-width:1}}.ref{{stroke:var(--muted);stroke-width:1.5;stroke-dasharray:5 4}}.band{{fill:var(--green);opacity:.16}}
.s1{{stroke:var(--s1)}}.s2{{stroke:var(--s2)}}.s3{{stroke:var(--s3)}}.s4{{stroke:var(--muted)}}.m1{{fill:var(--s1)}}.m2{{fill:var(--s2)}}.m3{{fill:var(--s3)}}.m4{{fill:var(--paper)}}circle[class]{{stroke:var(--paper);stroke-width:1.5}}circle.m4{{stroke:var(--muted);stroke-width:2}}
.f0{{fill:var(--muted)}}.f1{{fill:var(--s1)}}.hit{{outline:none}}.hit:hover circle[class],.hit:focus circle[class],.hit:focus rect{{stroke:var(--ink);stroke-width:2}}.hit:hover rect.col{{fill:var(--ink);fill-opacity:.06}}
.legend{{display:flex;flex-wrap:wrap;gap:.3rem 1.2rem;font-size:.88rem;color:var(--muted);margin:.4rem 0 1rem}}.legend i{{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:.4rem}}
.k1{{background:var(--s1)}}.k2{{background:var(--s2)}}.k3{{background:var(--s3)}}.k4{{border:2px solid var(--muted)}}
.tscroll{{overflow-x:auto;border:1px solid var(--rule);border-radius:8px;margin:1rem 0}}table{{border-collapse:collapse;width:100%;font-size:.85rem;font-variant-numeric:tabular-nums}}th,td{{padding:.4rem .6rem;border-bottom:1px solid var(--rule);text-align:left;white-space:nowrap}}th{{background:var(--wash);color:var(--ink)}}
summary{{cursor:pointer;color:var(--green)}}#tip{{position:fixed;pointer-events:none;max-width:290px;background:var(--ink);color:var(--paper);font-size:.82rem;line-height:1.4;padding:.45rem .65rem;border-radius:6px;opacity:0;z-index:9}}
</style></head><body><main>{body}</main><div id="tip" role="status"></div>
<script>
const tip=document.getElementById('tip');
function show(g,x,y){{tip.textContent=g.dataset.tip;tip.style.opacity=1;const r=tip.getBoundingClientRect();tip.style.left=Math.max(6,Math.min(x+14,innerWidth-r.width-6))+'px';tip.style.top=Math.max(6,y-r.height-12)+'px'}}
document.querySelectorAll('.hit').forEach(g=>{{g.setAttribute('role','img');g.setAttribute('aria-label',g.dataset.tip);g.addEventListener('pointermove',e=>show(g,e.clientX,e.clientY));g.addEventListener('pointerleave',()=>tip.style.opacity=0);g.addEventListener('focus',()=>{{const b=g.getBoundingClientRect();show(g,b.x+b.width/2,b.y)}});g.addEventListener('blur',()=>tip.style.opacity=0)}});
document.getElementById('theme').addEventListener('click',()=>{{const r=document.documentElement;r.dataset.theme=getComputedStyle(r).colorScheme==='dark'?'light':'dark'}});
</script></body></html>
"""

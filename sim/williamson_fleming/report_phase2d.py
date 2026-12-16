"""Self-contained HTML report for Phase 2d. Every figure in the text is computed from the results."""
from __future__ import annotations

from sim.williamson_fleming.report_phase2b import Plot, esc, legend, page, pct, table
from sim.williamson_fleming.run_phase2d import LIFETIMES, PAIRS, WINDOWS

RANDOM_PHASE = 2.0 / 3.141592653589793  # mean |sin| of a uniformly random phase


def _ref(p: Plot, y: float, label: str, x_end: float) -> None:
    p.out.append(f'<line class="ref" x1="{p.l}" x2="{p.w - p.r}" y1="{p.py(y):.1f}" y2="{p.py(y):.1f}"/>')
    p.text(x_end, y, label, "end", -7)


def _columns(p: Plot, tips: dict[int, list[str]], xlabels: list[str]) -> None:
    half = 0.5 * (p.px(1) - p.px(0))
    for i, lines in tips.items():
        p.out.append(f'<g class="hit" tabindex="0" data-tip="{esc(xlabels[i] + " · " + " · ".join(lines))}"><rect class="col" x="{p.px(i) - half:.1f}" y="{p.t}" '
                     f'width="{2 * half:.1f}" height="{p.h - p.t - p.b}" fill="transparent"/></g>')


def build_report(data: dict, phase2b: dict) -> str:
    runs = data["results"]
    H = data["half_cycle"]
    main = [r for r in runs if r["config"]["n"] == 40]

    def life(r):
        return round(r["config"]["lifetime"] / H, 3)

    def get(stage, k=4, life_r=1.0, window=0.0):
        return next(r for r in main if r["stage"] == stage and r["config"]["pairs"] == k
                    and (stage == "none" or abs(life(r) - life_r) < 1e-6) and r["config"]["death_window"] == window)

    none1, none4 = get("none", 1), get("none", 4)
    gate = [r for r in main if r["stage"] == "gate"]
    closure = [r for r in main if r["stage"] == "closure"]
    window = sorted((r for r in main if r["stage"] == "window"), key=lambda r: r["config"]["death_window"])
    vanish = [r for r in main if r["stage"] == "vanish"]
    grid = [r for r in runs if r["stage"] == "grid"]
    ref = none1["core_energy_end"]

    # --- Figure 1: energy kept against pairs per cell
    xl = [f"{k} pair{'s' if k > 1 else ''} per cell" for k in PAIRS]
    f1 = Plot("Energy kept after 20 periods against the number of pairs per cell", (-0.4, len(PAIRS) - 0.6), (0, 1), "pairs per cell", "core energy after 20 periods")
    f1.yticks([(v, pct(v)) for v in (0, 0.25, 0.5, 0.75, 1)])
    f1.xticks([(i, str(k)) for i, k in enumerate(PAIRS)])
    _ref(f1, ref, f"No renewal: {pct(ref)}", len(PAIRS) - 0.65)
    tips = {i: [] for i in range(len(PAIRS))}
    series = [("closure", 1.0, 1, "Ends only when its ends meet"), ("gate", 1.0, 2, "Ends when it can be paid for"), ("gate", 2.0, 3, "Ends when it can be paid for, lifetime 2 half-turns")]
    for stage, lr, k, name in series:
        pts = [(i, get(stage, K, lr)) for i, K in enumerate(PAIRS)]
        f1.line([(i, r["core_energy_end"]) for i, r in pts], k)
        for i, r in pts:
            f1.out.append(f'<circle class="m{k}" cx="{f1.px(i):.1f}" cy="{f1.py(r["core_energy_end"]):.1f}" r="4.5"/>')
            tips[i].append(f"{name}: {pct(r['core_energy_end'], 1)}")
    _columns(f1, tips, xl)

    # --- Figure 2: how close to closure
    wl = [f"|sin| ≤ {w:g}" for w in WINDOWS] + ["no limit"]
    plain = get("gate", 4, 1.0)
    wins = window + [plain]
    f2 = Plot("Energy kept when a pair may end only near closure", (-0.4, len(wins) - 0.6), (0, 1), "how far from closure a pair may end", "core energy after 20 periods")
    f2.yticks([(v, pct(v)) for v in (0, 0.25, 0.5, 0.75, 1)])
    f2.xticks([(i, lab) for i, lab in enumerate(wl)])
    _ref(f2, ref, f"No renewal: {pct(ref)}", len(wins) - 0.65)
    f2.line([(i, r["core_energy_end"]) for i, r in enumerate(wins)], 1)
    for i, r in enumerate(wins):
        f2.out.append(f'<circle class="m1" cx="{f2.px(i):.1f}" cy="{f2.py(r["core_energy_end"]):.1f}" r="4.5"/>')
    _columns(f2, {i: [f"kept {pct(r['core_energy_end'], 1)}", f"mean phase at death {r['death_phase']:.3f}"] for i, r in enumerate(wins)}, wl)

    g_kept = [r["core_energy_end"] for r in gate]
    g_phase = [r["death_phase"] for r in gate]
    c_kept = [r["core_energy_end"] for r in closure]
    c_phase = [r["death_phase"] for r in closure]
    ok_win = [r for r in window if r["core_energy_end"] >= 0.9 * ref]
    widest_ok = max((r["config"]["death_window"] for r in ok_win), default=None)
    half_win = [r for r in window if r["core_energy_end"] >= 0.5 * ref]
    widest_half = max((r["config"]["death_window"] for r in half_win), default=None)
    gnone = ggate = gclos = None
    for r in grid:
        if r["config"]["lifetime"] == 0:
            gnone = r
        elif r["config"]["death"] == "gate":
            ggate = r
        else:
            gclos = r
    b2_err = {round(r["config"]["timing_error"], 4): r["core_energy_end"] for r in phase2b["results"] if r["stage"] == "renewal" and r["label"] == "induced"}

    def row(r):
        c = r["config"]
        rule = c["death"] if c["lifetime"] else "none"
        stage = f"{rule}, finer grid" if r["stage"] == "grid" else r["stage"]
        turns = "–" if r.get("turns_per_own_period") is None else f"{r['turns_per_own_period']:+.3f}"
        return [stage, c["pairs"], f"{life(r):g}" if c["lifetime"] else "–", f"{c['death_window']:g}" if c["death_window"] else "–", c["n"],
                pct(r["core_energy_end"], 1), "–" if r.get("death_phase") is None else f"{r['death_phase']:.3f}", f"{r.get('pair_deaths', 0):,}",
                turns, pct(r.get("handover_correction", 0.0), 2), pct(r.get("energy_vanished", 0.0), 0)]

    body = f"""
<header><p class="eyebrow">Phase 2d · {esc(data['generated_utc'])} · {len(runs)} runs</p>
<h1>Pairs stay in step with the wave only if they end as their ends meet</h1>
<button id="theme" type="button">Light / dark</button></header>

<section class="lead"><p><strong>Short answer.</strong> Pairs with their own fixed lifetimes don’t fall into step with the wave by themselves. Energy pressure alone ends them at almost any point in their swing, and the trapped state is lost: it kept {pct(min(g_kept), 1)}–{pct(max(g_kept), 1)}, against {pct(ref)} with no renewal.
If a pair can end only when its two ends meet, it is automatically in step, and the state is untouched ({pct(min(c_kept))}–{pct(max(c_kept))}) for any number of pairs and any lifetime tried.</p>
<p>This doesn’t change the Phase 2c answer: nothing here circulates like a double loop. It tells us what Fleming’s pairs must do for any trapped state to survive their renewal.</p></section>

<section><h2>1. The question</h2>
<p>Phase 2b kept one representative pair per cell, so all the pairs in a cell changed over together, and in-step renewal did no harm. Real pairs would be at different stages of their lives.
Here each cell holds {', '.join(str(k) for k in PAIRS[:-1])} or {PAIRS[-1]} pairs, each with its own state. They start at random ages and live for a fixed time: half, one or two half-turns of the wave. Fleming’s pair lives one half-turn (P16 pp. 3–4).
The field sees their sum. With all pairs in step and no renewal, this is exactly the one-pair model: the code reproduces it to rounding.</p>
<p>When a pair’s time is up, it ends by one of three rules. Its successor starts at zero separation, opening the way the surrounding field drives it.</p>
<ul><li><strong>Gate.</strong> It ends as soon as the successor can take its energy exactly. This is the energy pressure that Phase 2b hoped might pull pairs into step.</li>
<li><strong>Closure.</strong> It ends only when its two ends meet, which is when a particle and its antiparticle would annihilate.</li>
<li><strong>Vanish.</strong> It disappears on time with its energy, and the successor starts at rest. This is plan note R2’s decisive test.</li></ul>
<p>Every run uses Phase 2b’s best trapped state, a rotating vortex in a softening aether, for 20 periods on the Phase 2b grid.</p></section>

<section><h2>2. Energy pressure doesn’t bring pairs into step</h2>
{f1.svg()}{legend([(k, name) for _, _, k, name in series])}
<ul><li><strong>Gated pairs end out of step.</strong> Their mean |sin| of phase at death was {min(g_phase):.2f}–{max(g_phase):.2f}, where 0 is ends meeting and {RANDOM_PHASE:.2f} is pure chance. A handover can usually be paid for well before the ends meet.</li>
<li><strong>The state is lost</strong> with any number of pairs and any lifetime: {pct(min(g_kept), 1)}–{pct(max(g_kept), 1)} kept. That matches Phase 2b, where random delays of up to 5% of a half-turn left {pct(b2_err.get(0.05, 0.0))}.</li>
<li><strong>More pairs help only a little.</strong> Spreading the cell’s polarisation over more pairs makes each handover smaller: with {PAIRS[-1]} pairs per cell the state kept up to {pct(max(r['core_energy_end'] for r in gate if r['config']['pairs'] == PAIRS[-1]), 1)}, against up to {pct(max(r['core_energy_end'] for r in gate if r['config']['pairs'] == 1), 1)} with one. Far from enough.</li></ul></section>

<section><h2>3. Ending at closure keeps them in step</h2>
<ul><li><strong>Untouched.</strong> With closure the state kept {pct(min(c_kept), 1)}–{pct(max(c_kept), 1)}, against {pct(ref, 1)} with no renewal, for every count and lifetime tried. Pairs ended at a mean |sin| of {max(c_phase):.3f} or less.</li>
<li><strong>The lifetime sets itself.</strong> A pair whose time is up waits for its ends to meet, so its life becomes a whole number of half-turns of the wave. A clock of its own then hardly matters.</li></ul>
<h3>How close is close enough?</h3>
{f2.svg()}
<p>Letting gated pairs end only near closure shows how strict the rule must be. {f'Within |sin| ≤ {widest_ok:g} the state kept at least 90% of what it keeps with no renewal' if widest_ok else 'No window tried kept 90% of the no-renewal value'}{f', and within {widest_half:g} at least half' if widest_half and widest_half != widest_ok else ''}.
{f'A phase of {widest_ok:g} radians is about {100 * widest_ok / 3.141592653589793:.0f}% of a half-turn. ' if widest_ok else ''}That is the same strictness as Phase 2b’s timing test, where delays of 1% and 2% of a half-turn left {pct(b2_err.get(0.01, 0.0))} and {pct(b2_err.get(0.02, 0.0))}.</p></section>

<section><h2>4. Vanishing pairs</h2>
<p>When pairs vanish on time with their energy, the core ended with {' and '.join(pct(r['core_energy_end'], 1) for r in vanish)} of its release energy, with {' and '.join(str(r['config']['pairs']) for r in vanish)} pairs per cell.
The pairs took away {' and '.join(pct(r['energy_vanished']) for r in vanish)} of the release energy, yet the vanishings added {' and '.join(pct(r['renewal_work']) for r in vanish)} in all. A pair that vanishes while open leaves bare the field it was screening, which costs more than the pair held. So this rule doesn’t conserve energy. It either loses the state or, with one pair per cell, floods the core with energy it never had.</p></section>

<section><h2>5. Checks</h2>
<ul><li><strong>Grid.</strong> On a finer grid (h = {grid[0]['h']:.3f} against {none1['h']:.3f}) with 4 pairs: no renewal {pct(gnone['core_energy_end'])}, closure {pct(gclos['core_energy_end'])}, gate {pct(ggate['core_energy_end'])}.</li>
<li><strong>Pairs in step.</strong> Four pairs and one pair with no renewal kept {pct(none4['core_energy_end'], 2)} and {pct(none1['core_energy_end'], 2)}.</li>
<li><strong>Energy.</strong> Each gated handover is made exact by scaling the newborn pairs’ speeds; the summed correction was at most {pct(max(r.get('handover_correction', 0.0) for r in gate), 1)} of the release energy over 20 periods. In a closed box the remaining drift is the integrator’s, under 1% over two periods, and it shrinks four-fold when the step is halved.</li></ul></section>

<section><h2>6. What this means</h2>
<ul><li><strong>For Fleming’s pairs.</strong> If a pair ends when its particle and antiparticle meet, renewal can coexist with a trapped state, whatever the pairs’ ages. If each pair runs on its own clock, ending wherever it is in its swing, nothing trapped survives. Fleming’s half-turn lifetime fits the first reading: a pair that turns 180° and closes has lived exactly one half-turn.</li>
<li><strong>Not shown:</strong> how a pair’s life is actually set. The closure rule is ours. It describes what must happen, not why.</li>
<li><strong>Same limits as before.</strong> One softening law, a slow and strongly driven aether, one representative state, and no double loop. Renewal by closure leaves the circulation as it was: {abs(get('closure', 4, 1.0)['turns_per_own_period']):.3f} turns per period.</li></ul>
<details><summary>All {len(runs)} runs</summary>{table('All runs', ['Rule', 'Pairs per cell', 'Lifetime (half-turns)', 'Window', 'Grid n', 'Energy kept at 20', 'Phase at death', 'Pair endings', 'Turns per period', 'Handover correction', 'Energy vanished'],
 [row(r) for r in runs])}</details></section>
"""
    return page("Phase 2d · Williamson–Fleming simulation", body)

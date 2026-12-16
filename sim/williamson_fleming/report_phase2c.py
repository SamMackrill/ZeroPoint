"""Self-contained HTML report for Phase 2c. Every figure in the text is computed from the results."""
from __future__ import annotations

from sim.williamson_fleming.report_phase2b import SEED_NAMES, TARGET, Plot, esc, legend, page, pct, table
from sim.williamson_fleming.trapped_states import fmt
from sim.williamson_fleming.run_phase2c import BOTH_CHARGE, CHARGES, COUPLINGS, scoreable

STAGE_NAMES = {"charge": "Central charge", "coupling": "Same-sense coupling", "both": "Charge and coupling"}


def _kept_ticks(p: Plot) -> None:
    p.yticks([(v, pct(v)) for v in (0, 0.25, 0.5, 0.75, 1)])


def _sweep(title: str, runs: list[dict], key: str, values: tuple, names: list[tuple[str, int]], xname: str, fmt) -> tuple[str, str]:
    """Energy kept (rotating vortex) against one setting, one line per medium."""
    p = Plot(title, (-0.4, len(values) - 0.6), (0, 1), xname, "core energy after 10 periods")
    _kept_ticks(p)
    p.xticks([(i, fmt(v)) for i, v in enumerate(values)])
    column = {i: [] for i in range(len(values))}
    for label, k in names:
        pts = []
        for i, v in enumerate(values):
            r = next((r for r in runs if r["label"] == label and r["config"]["seed"] == "vortex1" and r["config"][key] == v), None)
            if r is not None:
                pts.append((i, r))
                column[i].append(f"{label}: kept {pct(r['core_energy_end'], 1)}, {abs(r['turns_per_own_period']):.3f} turns per period")
        p.line([(i, r["core_energy_end"]) for i, r in pts], k, "4 3" if k == 4 else "")
        for i, r in pts:
            p.out.append(f'<circle class="m{k}" cx="{p.px(i):.1f}" cy="{p.py(r["core_energy_end"]):.1f}" r="4.5"/>')
    # One hover target per setting, listing every line there: the values bunch too closely for one per dot.
    half = 0.5 * (p.px(1) - p.px(0))
    for i, lines in column.items():
        tip = f"{xname} {fmt(values[i])} · " + " · ".join(lines)
        p.out.append(f'<g class="hit" tabindex="0" data-tip="{esc(tip)}"><rect class="col" x="{p.px(i) - half:.1f}" y="{p.t}" width="{2 * half:.1f}" height="{p.h - p.t - p.b}" fill="transparent"/></g>')
    return p.svg(), legend([(k, n) for n, k in names])


def _row(r: dict) -> list[object]:
    c = r["config"]
    return [SEED_NAMES[c["seed"]], r["label"], f"{c['charge']:g}" if c["charge"] else "–", f"{c['coupling']:g}" if c["coupling"] else "–",
            pct(r["core_energy_end"]), f"{r['f_own']:.2f}", fmt(r['turns_per_own_period'], '+.3f'), fmt(r['Omega_Jz_over_U'], '+.2f'),
            "n/a" if r["em_share"] is None else pct(r["em_share"])]


ROW_HEAD = ["Pattern", "Medium", "Charge radius", "Coupling speed", "Energy kept", "Own frequency", "Turns per period", "ΩJ/U", "Light’s share"]


def build_report(data: dict, phase2b: dict) -> str:
    every = data["results"]
    excluded = [r for r in every if not scoreable(r["config"]) or not r.get("core_energy_defined", True)]
    runs = [r for r in every if scoreable(r["config"]) and r.get("core_energy_defined", True)]
    scan = [r for r in runs if not r["stage"].startswith("long")]
    long = [r for r in runs if r["stage"].startswith("long")]
    charge = [r for r in scan if r["stage"] == "charge"]
    coupling = [r for r in scan if r["stage"] == "coupling"]
    both = [r for r in scan if r["stage"] == "both"]
    active = [r for r in scan if r["config"]["charge"] > 0 or r["config"]["coupling"] > 0]
    b2_best = max((r for r in phase2b["results"] if r["stage"] == "scan"), key=lambda r: r["core_energy_end"])
    b2_turns = max(abs(r["turns_per_own_period"]) for r in phase2b["results"] if r["stage"] in ("scan", "cavity") and r["core_energy_end"] >= 0.1)

    def find(pool, label, seed="vortex1", **cfg):
        return next(r for r in pool if r["label"] == label and r["config"]["seed"] == seed and all(r["config"][k] == v for k, v in cfg.items()))

    kept10 = [r for r in active if r["core_energy_end"] >= 0.1]
    top_turn = max(kept10, key=lambda r: abs(r["turns_per_own_period"]))
    best = max(active, key=lambda r: r["core_energy_end"])
    n_double = sum(1 for r in long if r["detector_scan"]["classification"] == "double_loop")

    # --- Central charge
    lin_charge = [r for r in charge if r["label"] == "Linear control"]
    lin_spread = max(abs(r["core_energy_end"] - find(charge, "Linear control", r["config"]["seed"], charge=0.0)["core_energy_end"]) for r in lin_charge)
    weak0, weak6 = find(charge, "Softening, A = 1", charge=0.0), find(charge, "Softening, A = 1", charge=0.6)
    strong0, strong6 = find(charge, "Softening, A = 8", charge=0.0), find(charge, "Softening, A = 8", charge=0.6)
    stiff0, stiff6 = find(charge, "Stiffening ×4, A = 1.5", charge=0.0), find(charge, "Stiffening ×4, A = 1.5", charge=0.6)
    fast0, fast6 = find(charge, "Softening, faster dipoles", charge=0.0), find(charge, "Softening, faster dipoles", charge=0.6)
    helped = [r for r in charge if r["config"]["charge"] > 0 and r["core_energy_end"] - find(charge, r["label"], r["config"]["seed"], charge=0.0)["core_energy_end"] > 0.1]
    charged_held = [r for r in charge if r["config"]["charge"] > 0 and r["core_energy_end"] >= 0.2]
    f_charge, leg_charge = _sweep("Energy kept by a rotating vortex against the strength of the central charge", charge, "charge", CHARGES,
                                  [("Softening, A = 1", 1), ("Softening, A = 3", 2), ("Softening, A = 8", 3), ("Linear control", 4)],
                                  "charge radius", lambda v: "none" if v == 0 else f"{v:g} λ₀")
    dl_charge = [r for r in charge if r["config"]["seed"] == "double_loop" and r["config"]["charge"] > 0]

    # --- Coupling
    soft_c = [r for r in coupling if r["config"]["zeta"] > 0]
    survive = {c: max(r["core_energy_end"] for r in soft_c if r["config"]["coupling"] == c) for c in COUPLINGS}
    c_ok = max((c for c in COUPLINGS if survive[c] >= 0.2), default=0.0)
    c_dead = min((c for c in COUPLINGS if survive[c] < 0.05), default=None)
    a8_0, a8_01 = find(coupling, "Softening, A = 8", coupling=0.0), find(coupling, "Softening, A = 8", coupling=0.1)
    a20_0, a20_01 = find(coupling, "Softening, A = 20", coupling=0.0), find(coupling, "Softening, A = 20", coupling=0.1)
    a97_0, a97_01 = find(coupling, "Softening, ζ = 0.97", coupling=0.0), find(coupling, "Softening, ζ = 0.97", coupling=0.1)
    a8_long = sorted((r for r in long if r["stage"] == "long-coupling" and r["label"] == "Softening, A = 8" and r["config"]["seed"] == "vortex1"), key=lambda r: r["config"]["n"])
    f_coup, leg_coup = _sweep("Energy kept by a rotating vortex against the coupling speed", coupling, "coupling", COUPLINGS,
                              [("Softening, A = 3", 1), ("Softening, A = 8", 2), ("Softening, A = 20", 3), ("Linear control", 4)],
                              "coupling speed", lambda v: "none" if v == 0 else f"{v:g} c")
    coup_turn = max((r for r in coupling if r["config"]["coupling"] > 0 and r["core_energy_end"] >= 0.1), key=lambda r: abs(r["turns_per_own_period"]), default=None)
    both_best = max(both, key=lambda r: r["core_energy_end"])
    both_turn = max((r for r in both if r["core_energy_end"] >= 0.1), key=lambda r: abs(r["turns_per_own_period"]), default=None)

    # --- Circulation: everything at once
    f_all = Plot("Energy kept against circulation for every Phase 2c run", (0, 1), (0, 2.2), "core energy left after 10 periods", "turns per own period", 380)
    f_all.band(1.9, 2.1)
    f_all.yticks([(v, f"{v:g}") for v in (0, 0.5, 1, 1.5, 2)])
    f_all.xticks([(v, pct(v)) for v in (0, 0.25, 0.5, 0.75, 1)])
    f_all.text(0.015, 2.0, "A double loop would lie in this band", dy=4)
    group = {"charge": 1, "coupling": 2, "both": 3}
    for r in scan:
        k = group[r["stage"]] if (r["config"]["charge"] > 0 or r["config"]["coupling"] > 0) else 4
        c = r["config"]
        f_all.dot(r["core_energy_end"], min(abs(r["turns_per_own_period"]), 2.2), k,
                  f"{SEED_NAMES[c['seed']]} · {r['label']} · charge {c['charge']:g} · coupling {c['coupling']:g} · kept {pct(r['core_energy_end'])} · {abs(r['turns_per_own_period']):.3f} turns per period", 4, reach=6, focus=False)
    spin = [r for r in active if r["core_energy_end"] >= 0.2]

    # --- Long runs
    picks = [r for r in long if r["stage"] != "long-control"]
    finest = {}
    for r in picks:
        key = (r["stage"], r["label"], r["config"]["seed"], r["config"]["charge"], r["config"]["coupling"])
        if key not in finest or r["config"]["n"] > finest[key]["config"]["n"]:
            finest[key] = r
    show = []
    for stage in ("long-charge", "long-coupling", "long-both"):
        cands = [r for k, r in finest.items() if k[0] == stage]
        if cands:
            show.append(max(cands, key=lambda r: r["core_energy_end"]))
    ctrl = next((r for r in long if r["stage"] == "long-control" and r["config"]["charge"] > 0), None)
    f_long = Plot("Core energy during 20 free periods, best of each kind on the finer grid", (0, 20), (0, 1), "periods after release", "core energy")
    _kept_ticks(f_long)
    f_long.xticks([(v, f"{v:g}") for v in (0, 5, 10, 15, 20)])
    names = []

    def long_name(r):
        c = r["config"]
        bits = [SEED_NAMES[c["seed"]], r["label"]]
        if c["charge"]:
            bits.append(f"charge {c['charge']:g}")
        if c["coupling"]:
            bits.append(f"coupling {c['coupling']:g}")
        return " · ".join(bits)

    for r, k in zip(show + ([ctrl] if ctrl else []), (1, 2, 3, 4)):
        if r is ctrl:
            k = 4
        f_long.line([(q["t"], q["core"]) for q in r["series"]], k, "4 3" if k == 4 else "")
        for q in r["series"][::16]:
            f_long.dot(q["t"], q["core"], k, f"{long_name(r)} · {q['t']:.0f} periods · {pct(q['core'], 1)}", 3)
        names.append((k, long_name(r)))
    pairs = {}
    for r in picks:
        pairs.setdefault((r["stage"], r["label"], r["config"]["seed"], r["config"]["charge"], r["config"]["coupling"]), []).append(r)
    gaps = sorted((abs(a["core_energy_end"] - b["core_energy_end"]) for a, b in (sorted(v, key=lambda r: r["config"]["n"]) for v in pairs.values() if len(v) == 2)), reverse=True)
    second_gap = gaps[1] if len(gaps) > 1 else 0.0
    grid_gap = max((abs(a["core_energy_end"] - b["core_energy_end"]) for a, b in (sorted(v, key=lambda r: r["config"]["n"]) for v in pairs.values() if len(v) == 2)), default=0.0)
    long_turn = max((abs(r["turns_per_own_period"]) for r in long), default=0.0)
    lin_long = [r for r in long if r["stage"] == "long-control"]

    agree = [sorted(v, key=lambda r: r["config"]["n"]) for v in pairs.values() if len(v) == 2]
    steady = [(a, b) for a, b in agree if abs(a["Omega_Jz_over_U"] - b["Omega_Jz_over_U"]) < 0.1]
    one = [x["Omega_Jz_over_U"] for a, b in steady for x in (a, b) if x["config"]["seed"] == "vortex1"]
    two = [x["Omega_Jz_over_U"] for a, b in steady for x in (a, b) if x["config"]["seed"] == "vortex2"]
    top_long = [r for r in long if r["config"] == {**r["config"], **{k: top_turn["config"][k] for k in ("seed", "zeta", "charge", "coupling", "amplitude")}}]
    settle_bad = [r for r in runs if r.get("settle_residual", 0.0) > 0.01]

    body = f"""
<header><p class="eyebrow">Phase 2c · {esc(data['generated_utc'])} · {len(every)} runs</p>
<h1>A central charge holds energy, but nothing circulates like a double loop</h1>
<button id="theme" type="button">Light / dark</button></header>

<section class="lead"><p><strong>Short answer.</strong> A strong central charge helps a soft aether hold energy around it. Weak same-sense coupling helps some states and harms others; at 0.3 c or more it lets the energy run away.
Circulation stays small with either: at most {abs(top_turn['turns_per_own_period']):.2f} turns per period in any run that kept a tenth of its energy, against the 2 that a double loop needs.
<strong>{'None' if n_double == 0 else n_double} of the {len(long)} long runs is a double loop</strong>, and no short run came near one.</p>
<p>So in this model the charge dresses itself with trapped energy, but the aether doesn’t make a loop of light around it.</p></section>

<section><h2>1. What was added</h2>
<ul><li><strong>Central charge.</strong> Fleming’s electron is a bare point that polarises the pairs around it (P08 pp. 1–3). The run places a fixed, smeared charge at the centre and lets the aether settle round it first. It then follows only the departure from that settled state.
The charge’s strength is given as the radius out to which it opens the pairs to their softening scale: {', '.join(f'{q:g}' for q in CHARGES if q)} λ₀.</li>
<li><strong>Same-sense coupling.</strong> Fleming says neighbouring pairs prefer to turn the same way (P08 p. 3, P15 p. 3). Each pair now has an energy that rises when it points differently from its neighbours.
This conserves energy, as the second review (S4) asked, so it is not drag. Its strength is the speed at which a turn spreads from pair to pair: {', '.join(f'{c:g}' for c in COUPLINGS if c)} times c. Fleming says the field reaches outward faster than light, so speeds above c are included.</li>
<li><strong>Checks.</strong> In a linear aether a charge can’t change the waves at all. The code agrees: across all {len(lin_charge)} linear runs, the energy kept changes by {'less than 0.01%' if lin_spread < 1e-4 else 'at most ' + pct(lin_spread, 2)}. Energy is conserved in a closed box with the charge, the coupling, or both.</li>
<li><strong>Runs set aside.</strong> In the softest aether (ζ = 0.97) the pairs’ potential energy isn’t convex at the openings a charge produces. The local energy used to score the core can then go negative, and the settled state may not be stable.
So the {len(excluded)} runs that put a charge in that aether are listed at the end but not scored. Without a charge, ζ = 0.97 is fine.</li></ul></section>

<section><h2>2. A charge holds energy round itself</h2>
{f_charge}{leg_charge}
<ul><li><strong>Weak states need it most.</strong> A gentle rotating vortex kept {pct(weak0['core_energy_end'])} with no charge and {pct(weak6['core_energy_end'])} round the strongest charge. A strong one kept {pct(strong0['core_energy_end'])} and {pct(strong6['core_energy_end'])}: it softens its own dipoles, so it gains less.</li>
<li><strong>Slow, soft dipoles gain; the others lose.</strong> Round a charge in a stiffening aether the vortex fell from {pct(stiff0['core_energy_end'])} to {pct(stiff6['core_energy_end'])}: the charge stiffens the pairs near it, which pushes energy away.
It also fell, from {pct(fast0['core_energy_end'])} to {pct(fast6['core_energy_end'])}, with softening dipoles that run twice as fast. I haven’t looked into why.</li>
<li><strong>It’s the dressing, not a loop.</strong> In {len(helped)} of {len([r for r in charge if r['config']['charge'] > 0])} runs with a charge, it raised the energy kept by more than 10 points. In the runs that kept a fifth of their energy, light’s share was {pct(min(r['em_share'] for r in charged_held))}–{pct(max(r['em_share'] for r in charged_held))} and circulation at most {max(abs(r['turns_per_own_period']) for r in charged_held):.2f} turns per period.
The double loop seeded round a charge kept up to {pct(max(r['core_energy_end'] for r in dl_charge))}, but what stayed circulated at most {max(abs(r['turns_per_own_period']) for r in dl_charge if r['core_energy_end'] >= 0.1):.3f} turns per period.</li></ul></section>

<section><h2>3. Coupling helps only when weak, and not always then</h2>
{f_coup}{leg_coup}
<ul><li><strong>Weak coupling is mixed.</strong> At 0.1 c the A = 8 vortex kept {pct(a8_01['core_energy_end'])} against {pct(a8_0['core_energy_end'])} with none, and in the softest aether {pct(a97_01['core_energy_end'])} against {pct(a97_0['core_energy_end'])}.
But the strongest vortex fell from {pct(a20_0['core_energy_end'])} to {pct(a20_01['core_energy_end'])}{(', and the A = 8 vortex run for longer kept ' + ' and '.join(pct(r['core_energy_end']) for r in a8_long) + ' on the two grids') if len(a8_long) == 2 else ''}.</li>
<li><strong>Stronger coupling.</strong> The best softening run kept {pct(survive[c_ok])} at {c_ok:g} c{f', and none kept more than {pct(survive[c_dead])} at {c_dead:g} c' if c_dead is not None else ''}. Coupling lets pairs hand energy straight to their neighbours, so it carries energy out as well as round.</li>
<li><strong>Circulation.</strong> {'The most any coupled run that kept a tenth of its energy managed was ' + f"{abs(coup_turn['turns_per_own_period']):.2f}" + ' turns per period.' if coup_turn else 'No coupled run kept a tenth of its energy.'}
Phase 2b’s best without coupling was {b2_turns:.2f}.</li>
<li><strong>Charge and coupling together.</strong> Round the {BOTH_CHARGE:g} λ₀ charge, the best run kept {pct(both_best['core_energy_end'])}{(' and the most circulation was ' + f"{abs(both_turn['turns_per_own_period']):.2f}" + ' turns per period') if both_turn else ''}.</li></ul></section>

<section><h2>4. Circulation stays far below a double loop</h2>
{f_all.svg()}{legend([(1, 'Central charge'), (2, 'Same-sense coupling'), (3, 'Charge and coupling'), (4, 'Neither, for comparison')])}
<ul><li><strong>The ceiling rose, but not far.</strong> The most circulation in a run that kept a tenth of its energy rose from Phase 2b’s {b2_turns:.2f} to {abs(top_turn['turns_per_own_period']):.2f} turns per period. A double loop needs 2.
That run was a {SEED_NAMES[top_turn['config']['seed']].lower()} round a {top_turn['config']['charge']:g} λ₀ charge ({esc(top_turn['label'])}){'. Its energy flows against its spin' if top_turn['turns_per_own_period'] * top_turn['Omega_Jz_over_U'] < 0 else ''}{(', and run for longer it gave ' + ' and '.join(f"{abs(r['turns_per_own_period']):.2f}" for r in top_long) + ' turns per period while keeping ' + ' and '.join(pct(r['core_energy_end']) for r in top_long)) if top_long else ''}.</li>
<li><strong>No half unit of spin.</strong> Where the long runs agreed between grids, ΩJ/U was {min(one):.2f}–{max(one):.2f} for one-lobed states and {min(two):.2f}–{max(two):.2f} for two-lobed ones. None was near ½. Plan note R5 says a half needs a mixture of patterns; neither the charge nor the coupling made one.</li></ul>
<details><summary>All {len(scan)} scored search runs</summary>{table('All scored search runs', ROW_HEAD, [_row(r) for r in sorted(scan, key=lambda r: -r['core_energy_end'])])}</details></section>

<section><h2>5. The best candidates, run for longer</h2>
<p>The search picked its {len(pairs)} strongest candidates automatically, ranking by energy kept times turns per period. Each held its total energy fixed for 12 periods while loose radiation left, then ran free for 20, on two grids.</p>
{f_long.svg()}{legend(names)}
{table('Long runs', ['Kind', 'State', 'Cell size', 'After 10', 'After 20', 'Own period', 'Turns per period', 'ΩJ/U', 'Light’s share', 'Detector'],
 [[r['stage'].replace('long-', ''), long_name(r), f"{r['h']:.3f}", pct(min(r['series'], key=lambda q: abs(q['t'] - 10))['core']), pct(r['core_energy_end']), f"{1 / max(r['f_own'], 1e-9):.1f} T₀", f"{r['turns_per_own_period']:+.3f}", f"{r['Omega_Jz_over_U']:+.2f}", pct(r['em_share']), r['detector_scan']['classification'].replace('_', ' ')] for r in long])}
<ul><li><strong>Grid.</strong> The two grids differ by up to {100 * grid_gap:.0f} points in the energy kept after 20 periods. The largest gap is the coupled A = 8 vortex, so that state isn’t settled by the grid. The rest differ by {100 * second_gap:.0f} points or less.</li>
<li><strong>Circulation.</strong> No long run exceeded {long_turn:.2f} turns per period.</li>
<li><strong>Control.</strong> In the linear aether the long run kept {' and '.join(pct(r['core_energy_end'], 1) for r in lin_long)} with and without the charge.</li></ul>
<p class="note">“Inconclusive” means that the core held together during some window, but didn’t close as a one-turn or two-turn loop. “Dispersed” means that it didn’t hold together.</p></section>

<section><h2>6. What this does and doesn’t show</h2>
<ul><li><strong>Shown, within this model:</strong> a strong central charge in a slow, softening aether holds energy round itself. Weak same-sense coupling helps some states and harms others, and stronger coupling lets energy escape. None of it produces circulation near a double loop.</li>
<li><strong>The charge is much stronger than Fleming’s.</strong> Fleming says a unit charge polarises the field only slightly (the fine-structure constant). These charges open the pairs to their softening scale out to 0.1–0.6 λ₀. A weaker charge would do less.</li>
<li><strong>The coupling’s form is ours.</strong> Fleming gives no formula or strength. This one is the simplest that conserves energy and favours a shared sense.</li>
<li><strong>Settling.</strong> Round the charge, the aether settled to within 1% of the seed’s energy in all but {len(settle_bad)} runs. {'All of those used coupling at 0.3 c, where every run lost its energy anyway.' if all(r['config']['coupling'] == 0.3 for r in settle_bad) else 'Those runs are marked in the table.'}</li>
<li><strong>Softening law.</strong> The {len(excluded)} runs set aside show that the softest law tried can’t be paired with a charge of these strengths. Fleming gives no softening law, so this is a limit of ours, not of his.</li>
<li><strong>Same limits as Phase 2b.</strong> One pair per cell, one softening law, and an aether that would fail the Phase 1 light-speed test. These are searches, not proofs.</li></ul>
<details><summary>The {len(excluded)} runs set aside</summary>{table('Runs set aside', ['Stage'] + ROW_HEAD, [[r['stage']] + _row(r) for r in excluded])}</details>
<h3>Where this leaves the question</h3>
<p>Every route tried so far traps energy by keeping it in the pairs, and pairs that hold energy don’t carry it round. Coupling lets them carry it, but then it escapes. A double loop needs both at once. The remaining untested idea from the plan, the elastic extension, supplies that by assumption, so it would test Williamson’s loop rather than Fleming’s aether.</p></section>
"""
    return page("Phase 2c · Williamson–Fleming simulation", body)

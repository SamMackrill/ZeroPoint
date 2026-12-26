# A view into the Luminiferous Aether

This is a visualisation laboratory for exploring the work of Ray Fleming, detailed in his book *The Zero-Point Universe* and his many published papers. Tragically, Ray died in 2024. You can find his [YouTube channel](https://www.youtube.com/@rayfleming2053) among the source material for this work. It is an experimental, evolving project and is **not yet scientifically accurate**; its visualisations are illustrative explorations, not validated physics.

## Explore ZeroPoint

Start with the [field guide](https://saffron-solace-dyj7.here.now/docs/fleming-field-guide.html) for Fleming’s proposed mechanisms, sources, calculations and open questions. The [book companion](https://saffron-solace-dyj7.here.now/book/) follows the printed figures in chapter order. The [laboratory](https://saffron-solace-dyj7.here.now/) lets you change the settings of six illustrative models. The [Vortex lab](https://saffron-solace-dyj7.here.now/vortex-lab/) replays 3D runs that ask whether light held by a charge could behave like an electron.

For example, read [how a photon passes from pair to pair](https://saffron-solace-dyj7.here.now/docs/fleming-field-guide.html#photon), open [Figure 5-1](https://saffron-solace-dyj7.here.now/book/#/ch/5/5-1) and step through [the induction sequence](https://saffron-solace-dyj7.here.now/#/light/induction). **Help → Sources** in each lab returns to the relevant passage. The [standalone HTML guide](docs/fleming-field-guide.html) also works offline.

The laboratory starts with the [medium lifecycle model](docs/model-specification.md), based on the [supplied ZPF blueprint](docs/Ray%20Fleming's%20Zero-Point%20Field%20Physics_%203D%20Simulation%20Blueprint.md).

## Fidelity to Fleming

On 10 November 2026 the five laboratories were audited against Fleming's papers and *The Zero-Point Universe*, and changed where they departed from his text and figures. The reading, the findings and before/after screens are in [the fidelity review](docs/fleming-fidelity-report.html). In short: a zepton makes a half-turn in its lifetime and opens to its own wavelength; a photon's central pair spans half the photon wavelength and produces the field, which collapses and reverses at each hand-off; pairs round an electron are born at random and polarize by a share that thins with distance, with one shared rotation preference; mass can be explored as the zero-point energy a shell excludes; the chain of zeptons between opposite charges shortens; and the Casimir plates are drawn with every wavelength outside and only the short ones between.

## Reading the book alongside

The [interactive companion](book/index.html) follows *The Zero-Point Universe* chapter by chapter, with a diagram for each of the book's 86 figures and an explorer for each chapter that has none. The notes distinguish Fleming’s claims from calculations and display choices. They flag differences between the text and figures, link to related laboratory scenarios and identify open questions. Two appendices supply what the book lacks: its 133 endnotes gathered by chapter, and an index. Open `/book/` on the dev server or the deployed site. [How it is built and checked](docs/book-companion.md).

## Planned experiments

The [companion backlog](src/book/future.ts) appears at `/book/#/future`. The following items include extensions to existing labs.

- **Casimir Effect** — an ideal plate pressure/energy reference is now available in the van der Waals experiment. The full 3D boundary model remains in the [Casimir experiment plan](docs/planned-experiments/casimir-effect.md).
- **Lamb Shift** — energy-level comparisons showing the small shift associated with an atom’s interaction with its surrounding field, with any proposed zero-point-field explanation kept separate from the reference result.
- **Double Slit Experiment** — Fleming's single-photon argument (book ch. 19, Fig. 19-3) is now a laboratory: see [the model notes](docs/double-slit-model.md). A screen pattern and one-slit and which-path cases are [not built](docs/planned-experiments/double-slit.md).
- **Local dipoles and a double loop** — [test formation separately from persistence](docs/fleming-field-guide.html#double-loop-investigation). The geometry comes from Williamson and van der Mark.
- **Two electrons at a known centre distance** — [compare the paper’s numbers](docs/fleming-field-guide.html#electron-gap) with a fixed-radius calculation before assigning a crossover to a surface gap.
- **Wavelets and detectors** — [compare the later barrier account](docs/fleming-field-guide.html#apertures) with the straight-line timing in the current lab. The detection rule remains open.

These are proposals. The existing visualizations illustrate the source arguments without experimental validation.

## Run locally

Node.js 22.12+ is required (developed with Node 24).

```powershell
npm ci
npm run dev
```

Open <http://127.0.0.1:5174>. The simulation, fonts and controls run locally; there are no runtime CDN dependencies or account requirements. Serve the app through Vite or a static HTTP server; do not open the application HTML with `file://` because it uses a module worker.

## Use the laboratory

Every experiment opens in the same workbench: the **rail** (experiments and their scenarios) on the left, the **viewport** with the **timeline bar** under it, the **dock** (readouts, plots, ledger, events and Compare) below, and the **inspector** (Setup, View and Selection) on the right.

- **Run.** **Run/Pause** (Space), **Step** (→), **+1 τ** (Shift →), next and previous event (] and [), **Reset** (Home), slower and faster (< and >). **Capture** (C) keeps up to eight ◆ checkpoints on the timeline; click one to restore it. Runs start paused and pause when the tab is hidden.
- **Set up.** Setup changes apply at once, or wait behind **Apply** (Ctrl ⏎) for parameters marked ↻, which restart the run. Each ⓘ gives a control's caveat; the full context is in **Help**.
- **Look.** Drag to orbit, scroll to zoom, and switch camera presets (1–4). Show or hide layers in **View**. The split view (`\`) puts a linked pane beside the viewport, such as a dipole close-up, the equatorial section or a source figure.
- **Select.** Click to select (a drag orbits instead), Esc to clear, and F to focus the camera on the selection.
- **Compare.** **Dock › Compare** pins the current configuration as B. Change A and B keeps up with A's tick: plots draw B dashed, the readout strip shows Δ, and the tab lists the parameters that differ. Right-click a ◆ checkpoint, or use **Load as B…**, to pin B from there.
- **Keep.** **Save** (Ctrl S), **Load** (Ctrl O) and **Export ▾** (PNG image, CSV). The address bar records the lab, scenario and whatever you changed, so **Copy link** (Ctrl Shift C) shares that state. **Help › Saved views** holds named links, such as the electron video's shared rotation.
- **Find.** Ctrl K opens the command palette: every scenario, layer, parameter and action, with its shortcut. ? opens **Help**: About (this scenario, units and constants, sources), Saved views and the full keyboard map.
- **Settings.** The header's gear sets **Reduce flashing & camera motion** (it follows your system setting at first) and **Show debug telemetry** for every lab. Ctrl B, Ctrl I and Ctrl J show or hide the rail, inspector and dock; Ctrl . hides all three.
- **Smaller screens.** Tablets open the rail and inspector as overlays, with the dock collapsed to its readout strip. Phones are a basic viewer: the viewport, the timeline and the readouts, with Setup, View and Selection in a bottom sheet.

Choose **Light through the zero-point field** in the library to explore the new [illustrative induction experiment](docs/light-model.md). Adjust wavelength, polarization and direction, step each handoff, pin a pair, inspect field/probe plots and save or replay the sequence. Switching laboratories keeps their separate state and pauses playback.

This release implements the medium MVP and the illustrative light sequence from [the HTML development plan](docs/simulation-plan.html). It does not implement microscopic medium force laws, emergent constants, calculated photon coupling, stable particle shells, exchange events or cosmology. The energy reservoir is bookkeeping for the assigned fluctuation energy, not a complete physical energy/momentum model.

Choose **Electron in the zero-point field** for stationary electric polarization, local spin rotation with counter-moving charge-shell layers and a moving electron’s magnetic response. The [electron model](docs/electron-model.md) includes optional Faraday lines from the dipole polarization, a fixed probe, replay, inspection, checkpoints and exports, with [source notes](docs/electron-source-notes.md) extracted from Fleming’s three electron papers.

Choose **Van der Waals & vacuum pressure** for a three-stage experiment based on Chapter 3 of *The Zero-Point Universe*: induce a dipole, animate correlated fluctuations, then adjust conducting plates to explore pressure from a change in zero-point interaction energy. It includes the four extracted source figures, normalized London energy/force, ideal Casimir pressure/force/energy, a gap plot and CSV sweep export. The [model and source notes](docs/van-der-waals-model.md) distinguish Fleming's dipole interpretation from the analytic references.

Choose **Extended Casimir effect** to explore [charge interactions through short-lived Zeptons](docs/casimir-model.md), based on Section 4 of Fleming’s paper. Switch electron/electron and electron/proton, follow random births through alignment and collapse, compare local pressure colours and histories, inspect one lifetime in slow motion, and release the charges to illustrate their response. Pressure and acceleration are qualitative model choices. The separate parallel-plate Casimir experiment remains planned.

## Build and validate

```powershell
npm run check
npm test
npx playwright install chromium
npm run test:e2e
npm run build
npm run preview
```

The build produces `dist/`, including the docs and fonts. It can be hosted as a static site; `base: './'` permits serving from a subdirectory. The local production preview uses <http://127.0.0.1:4173>. Browser tests use software-rendered Chromium for functional coverage, not performance claims.

The dev server and browser tests use port 5174 unless `ZP_PORT` is set, so separate worktrees can run side by side. Browser tests start their own server; set `ZP_REUSE=1` to reuse one you already started. CI runs the same checks on every pull request, plus visual baselines (`tests/visual`, recorded on Linux CI), a per-lab render budget, a copy inventory that keeps every explanation and caveat, and a bundle-size report (`node scripts/bundle-size.mjs`).

The UI redesign is delivered as stacked pull requests (`ui/NN-*` branches) with manually triggered CodeRabbit reviews; see §16 of the [UI redesign plan](docs/ui-redesign-plan.html). `npm run stack -- status` summarises the stack and the hourly review gate.

Core tests exercise deterministic replay, seed zero, conservation bookkeeping, multiple arrivals per tick, capacity rejection, disabled births, lifetime/energy relationships, snapshot independence and hostile imports. Browser tests exercise transport controls, inspection, checkpoints, download/import, malformed files, presets, layers and mobile drawers.

## Structure

`src/model` contains the deterministic reference simulation; `src/simulation` owns worker scheduling and transport; `src/rendering` owns the Three.js WebGL 2 scene; `src/app` contains the React workspace; `src/persistence` validates medium experiment files. `src/light` and `src/electron` contain their separate models, workers, renderers and workspaces. The initial app is archived in `docs/legacy/`. No application code depends on it.

See [docs/README.md](docs/README.md) for the preserved blueprint, initial investigation, model specification and original plan.

## Publish updates

The reserved site is https://saffron-solace-dyj7.here.now/. Its non-secret slug and output directory are stored in [`here-now.json`](here-now.json). Run `npm run deploy` to build and update that same site. The build copies the Vortex lab’s pages from `sim/williamson_fleming/output` and its front page from `sim/williamson_fleming/site` to `vortex-lab/`. The helper uses `HERENOW_API_KEY` or `~/.herenow/credentials`; credentials are never put in the repo or browser bundle. The ignored `.herenow/` directory retains the last published version for stale-update protection. Inspect and reconcile remote changes if the publisher reports a version conflict.

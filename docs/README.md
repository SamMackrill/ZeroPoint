# ZeroPoint planning documents

## Physics sources

Start with the [illustrated guide to Ray Fleming’s zero-point universe](fleming-field-guide.html). It brings together his proposed mechanisms, worked calculations, revisions and unresolved questions. Open the HTML file directly to read, search and repeat the calculations offline.

On the [published site](https://saffron-solace-dyj7.here.now/docs/fleming-field-guide.html), the [chapter notes](fleming-field-guide.html#chapters) open the matching interactive chapters. Links marked **Explore** open related figures and laboratory scenarios. Each chapter links back to its notes. Each laboratory links back to the relevant section under **Help → Sources**. On a phone, open **Contents** in the guide or **Menu** in the companion.

**Critical question for a future investigation**

[Can Fleming’s local dipole interactions in the aether generate Williamson and van der Mark’s double-loop topology?](fleming-field-guide.html#double-loop-investigation) The first test is whether the pattern forms without prescribing a toroidal path. Whether an imposed loop can persist is a separate question.

The [Williamson–Fleming simulation plan](planned-experiments/williamson-fleming-plan.html) illustrates both experiments and sets out the proposed local equations, controls and tests for a first return after two circuits.

- [Follow the argument](fleming-field-guide.html#outline) or [review internal inconsistencies and open questions](fleming-field-guide.html#questions).
- [Did Fleming treat the aether as an elastic solid?](fleming-field-guide.html#elastic-aether) Follow his references to elasticity, [trace the terminology through crystal optics and Maxwell](fleming-field-guide.html#crystal-optics) and [compare Chantal Roth’s elastic medium](fleming-field-guide.html#roth-elasticity).
- [Read Gardi’s interpretation of light alongside Planck and Fleming](fleming-field-guide.html#gardi), [compare the two spectral curves](fleming-field-guide.html#gardi-spectrum) or [check the stellar surface flux argument](fleming-field-guide.html#stellar-flux).
- [Explore Williamson and van der Mark’s double loop as a possible origin of electric sign](fleming-field-guide.html#toroidal), [compare their spin calculation with Fleming’s](fleming-field-guide.html#electron-spin) or [find the same passage in either PDF](fleming-field-guide.html#toroidal-copies).
- [Find a paper](fleming-field-guide.html#sources), [locate a passage in a recording](fleming-field-guide.html#videos) or [check the Gemini handover](fleming-field-guide.html#handover). Search for `P03` to see a source or `@P03 radius` for passages about radius that cite it.
- [Read the 2001 chapter map](fleming-field-guide.html#earlybook), [check the 81 conclusions of the 2012 book by chapter](fleming-field-guide.html#chapters) or [explore the 100 topics from 2017](fleming-field-guide.html#topics-2017).
- [Find a chapter in either edition of *Goodbye Quarks*](fleming-field-guide.html#goodbye), [compare its estimates with the later papers](fleming-field-guide.html#book-masses) or [filter and export the onium tables](fleming-field-guide.html#catalogue).
- [Check coverage, reading methods and outstanding source requests](fleming-field-guide.html#access).

The [source register](fleming-field-guide.html#sources) distinguishes files reviewed from files hosted. The public guide links to chapter notes, source records or another copy when a PDF is held separately. When you open the file from disk with JavaScript enabled, the original page links expect the same filenames in `docs/papers/` and `Goodbye Quarks_ The Onium Theory.pdf` beside the guide. Links to the interactive apps then use here.now.

To play the recordings offline, [choose the archive folder](fleming-field-guide.html#archive) in the guide. The selection stays in the current tab. Unmatched links open YouTube and require internet access. Git ignores `docs/Ray Fleming Videos/`, the local book and its print scans. [The site build](../scripts/copy-docs.mjs) also excludes the working handover and six separately held background files.

## Development plans

Start with [the HTML development plan](simulation-plan.html). Open it directly in a browser; it has no external assets and works offline. It includes blueprint analysis, technology selection, an illustrative workspace layout, implementation stages, and validation criteria.

The [UI redesign plan](ui-redesign-plan.html) proposes a single workbench shell for every experiment, with a fixed viewport, unified timeline and dock, and an on-demand info layer. It includes an audit of the current UI, annotated wireframes, a keep/move/cut control inventory, design tokens, a phased implementation roadmap, and the stacked-PR delivery process gated by CodeRabbit reviews. Like the development plan, it is a self-contained HTML file that works offline. It covers the interface only; model behaviour is out of scope. The [proposed colour tokens](ui-tokens-preview.html) page (UI 01d) shows every current stylesheet colour beside the token it would become; regenerate it with `node scripts/tokens-preview.mjs`.

- [Original supplied blueprint](Ray%20Fleming's%20Zero-Point%20Field%20Physics_%203D%20Simulation%20Blueprint.md), copied byte-for-byte on 7 September 2026. SHA-256: `FE939FE05D90A6A3B5AEA825C07C40C39179E87F4CE1D4F29FB7A6214D1019A5`.
- [Disposable renderer investigation](investigations/rendering-spike.html), [method and findings](investigations/README.md), and [raw results](investigations/results.json).

To run the investigation, serve the repository from a terminal:

```powershell
python -m http.server 5173 --bind 127.0.0.1
```

Then open <http://127.0.0.1:5173/docs/simulation-plan.html>. The investigation uses Three.js 0.185.1 from jsDelivr and needs internet access; it requires no npm installation. The HTML plan itself needs neither a server nor internet access.

The original `index.html` and `dipole-worker.js` are archived in `docs/legacy/`. The new React/TypeScript application now implements the medium lifecycle MVP. See [implementation status](implementation-status.md), [the current model specification](model-specification.md) for equations, scope and remaining model gates, and [the repository README](../README.md) for running and testing it. The HTML plan is retained as the original proposal; it is not the release-status source.

Verification: the blueprint copy matches its source SHA-256; local HTML links and anchors resolve; inline plan JavaScript and the spike pass JavaScript syntax checks; the scenario descriptions respond in the browser. The plan was checked for document overflow at desktop width and in a 390-pixel iframe (no horizontal document overflow; navigation becomes static). Renderer evidence and preview limitations are recorded with the investigation. Printing is provided through the browser; exported PDF appearance has not been inspected.

The [Fleming fidelity review](fleming-fidelity-report.html) (10 November 2026) records a source-by-source reading of the papers and book, an audit of each laboratory against them, the model changes that followed and [before/after screens](fidelity-previews/index.html). "Before" is the commit the review started from, `c424ae7`. To capture the screens again, check that commit out beside this one and name it as the "before" worktree:

```sh
git worktree add ../zeropoint-before c424ae7
npm ci --prefix ../zeropoint-before
BEFORE_WORKTREE=../zeropoint-before
node scripts/compare-screens.mjs --before "$BEFORE_WORKTREE" --out docs/fidelity-previews --set fidelity --title 'Fleming fidelity review'
```

The previews page prints the full command it was made with, including its description.

The [book companion](book-companion.md) describes the interactive companion to *The Zero-Point Universe* (`book/index.html`). It covers the companion's conventions, its checks, and the places where the book's text and figures disagree.

## Experiments and open questions

The [companion backlog](../src/book/future.ts) appears under **Future simulations** at `/book/#/future`. Three field guide questions extend the list.

- Can a [double loop](fleming-field-guide.html#double-loop-investigation) form from local interactions? Test persistence separately.
- What changes in the [two-electron force comparison](fleming-field-guide.html#electron-gap) if the radius varies at a fixed centre distance?
- In the [later barrier account](fleming-field-guide.html#apertures), when would two wavelets acquire a new centre? Distinguish the two detector locations.

### Laboratory notes and plans

- [Van der Waals & vacuum pressure](van-der-waals-model.md): implemented polarization, correlated-dipole and plate-pressure stages based on Chapter 3, with original extracted figures, analytic references and a CSV gap sweep.

- [Extended Casimir effect — charge interactions](casimir-model.md): implemented illustrative Zepton turnover, alignment, gap filling, pressure changes and electron/electron versus electron/proton motion tendencies, based on [Section 4 of Fleming's paper](papers/Electromagnetic%20Motion%20as%20an%20Extended%20Casimir%20Effect.pdf#page=3).
- [Electron video refinement](electron-video-notes.md): timestamped video interpretation, implemented charge-motion, flux and radius/rate investigations, plus proposed torque, mass-budget and positron experiments.

- [Casimir effect — adjustable parallel plates](planned-experiments/casimir-effect.md), including controls, reference physics and implementation gates.
- [Lamb shift](planned-experiments/lamb-shift.md), with reference/shifted energy-level comparisons and future zero-point-field modelling gates.
- [Double slit — implemented illustrative model](double-slit-model.md): Fleming's single photon from A to B past two slits (book ch. 19, Fig. 19-3), with an open path for reference and the fields held to light speed. [What is not built](planned-experiments/double-slit.md): a screen pattern, a single slit and which-path detection.
- [Light through the zero-point field — implemented illustrative model](light-model.md), with its [experiment plan and future gates](planned-experiments/light-through-zero-point.md): an energy wave carried by successive induced, counter-rotating pairs, with scene controls, source references and timing/coupling decisions. Based on the supplied [Photons as Quantum Electron-Positron Composites paper](papers/Photons%20as%20Quantum%20Electron-Positron%20Composites.pdf).

- [Electron in the zero-point field](electron-model.md): implemented electric alignment, local spin rotation and moving-electron magnetic response. [Extracted details from the three electron papers](electron-source-notes.md) link the source sections and distinguish illustrative choices from analytic reference fields.

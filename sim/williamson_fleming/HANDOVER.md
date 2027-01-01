# Handover, 31 December 2026

For whoever goes on with this lab. The [review page](https://saffron-solace-dyj7.here.now/vortex-lab/review.html) tells the story in plain words, and the [README](README.md) lists every study. This note has only what those two don't say.

## Where things stand

- **The aim** is John Williamson's electron in Ray Fleming's aether. We judge it by what instruments read, not by theories. There are no quarks in Fleming's system, so we use what detectors counted instead.
- **The electron we go on with** is Dirac's wave with nothing to hold it (`beat.md`). It goes round a circle of Williamson's size, fits together after two rounds, looks like a point when hit, and keeps apart from another one (`swap.md`).
- **The list on the overview**: 5 done, 8 partly, 1 still to do. The one that is left is the weight.
- **The newest result** (`chime.md`): if pairs that hold each other tipped give things their weight, the aether can ring. It would hold on to things as the particle of 125 GeV does. But in the simplest sum it rings at 345 GeV, 2.76 times too high.

## The next sum

Do `chime` again with a pull that reaches far, like that of a charge. `weight.py` already has the weight for such a pull (`reach`), with its edge at π/3. What is missing is the ring: how the weight answers if one pushes it at some energy.

- [Michio Hashimoto](https://arxiv.org/abs/hep-th/9805035) finds about 1.4 times the weight for a pull that stays the same at all energies, together with one that acts near by. That is the check to pass first. For us it means about 244 GeV.
- He also says what happens if the pull changes with energy. Our pull does change (`strength.md`). It would take 0.73 times the weight to get to 125.1 GeV.
- If the ring stays far above 125 GeV, say so. Then this way to weight is in trouble.

After that: what pulls hard enough (charges are far too weak), and an aether that remembers what has been there.

## Questions for the owner

There are four on the review page: which electron, whether the aether may have wheels between its pairs, what comes next, and whether Dirac's full sea is part of Fleming's aether. The [three-electron comparison](https://saffron-solace-dyj7.here.now/vortex-lab/review.html#electrons) shows what we put in and what came out.

## How to work on it

1. **A study is** a module (`x.py`, with `python -m sim.williamson_fleming.x`), its results in `output/x.json`, a solver for the browser (`x_world.js`), a tab (`x_view.html.in`, `x_view.js`), a text (`x.md`), and tests for Python, the solver and the browser.
2. **Where a tab is wired in**: `ball_lab.html.in`, `vortex_lab.py`, and `ball_lab.js`. In `ball_lab.js` its key goes last in `names`, and in a chapter of `CHAPTERS`. The lists of `draw` and `tick` follow the order of `names`. If they don't match, another tab opens.
3. **Where a result is told**: `README.md`, `site/index.html` with its picture, `site/review.html`, and `story_view.js` with its card and the list of needs.
4. **Build** with `python -m sim.williamson_fleming.vortex_lab --reuse`. In a fresh checkout, run it once without `--reuse`, which makes the films that it takes from `__pycache__/lab` later on. The built pages are in git. `vortex_lab.html` has about 77 MB. Its four largest replay archives load together using browser gzip support. The standalone pages still load their JSON directly.
5. **Test** with `python -m unittest sim.williamson_fleming.tests.test_x`, `npx vitest run`, `npx tsc -p . --noEmit`, and `npx playwright test williamson-fleming -g "…" --project=functional`.
6. **Publish** with `npm run build && node scripts/publish-here-now.mjs`. It needs `.herenow/state.json` from the main checkout, and that file must be copied back afterwards.

## Easy to get wrong

- "It is not new" is no fault. We look for what lies underneath what is known.
- The aether lies between things, and light is energy running through it. So never write that there is "less light between them".
- Zeptons probably don't move. They pass their state on to new ones.
- Our electrons that sit in a hole are lumps. Only Dirac's free wave looks like a point.
- The sum of 1993 by David and Sidney Kahana is often quoted for 125 GeV. We did it again and got 183, so don't lean on it.

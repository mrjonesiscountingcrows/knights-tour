# Knight's Tour visualizer

Interactive visualizers for the Knight's Tour puzzle: can a knight visit every square of a board exactly once?

Each version is a single HTML file with no build step. Open it in a browser, or turn on GitHub Pages to get a link.

| Version | Folder | What it does |
|---|---|---|
| 1 | [`v1/`](v1/index.html) | Watch the computer search for a tour (Warnsdorff's rule, backtracking, or both) on 5×5 to 12×12 boards, open or closed. Step through the replay, or try the tour yourself. |
| 2 | [`v2/`](v2/index.html) | Everything in version 1, plus **roadblocks**: block up to 10 squares and see how much harder the route becomes. Includes a with/without comparison and a disruption experiment that charts moves tried and search time as roadblocks increase. |

## Opening it

- **On your computer:** download the repository and double-click `index.html` (or `v1/index.html` / `v2/index.html`).
- **As a website:** in the repository on GitHub, go to **Settings → Pages**, set the source to the `main` branch and the root folder, and save. The site will be at `https://<your-username>.github.io/knights-tour/`.

## Versions

Each version is also tagged in git (`v1.0`, `v2.0`), so you can always get back to the exact files.

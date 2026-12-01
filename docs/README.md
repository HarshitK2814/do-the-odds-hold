# Static showcase

- Build from the project folder: `.venv/Scripts/python scripts/build_showcase.py`.
- Open `docs/index.html` directly, or serve `docs/` with `python -m http.server`.
- Deploy the **contents of docs/** to any static host. No server runtime, CDN, build service or API key required. `.nojekyll` supports GitHub Pages.
- For Filed & Tested, run `python website/build.py` from the parent workspace. Deploy `website/dist/`.
- Rebuild the showcase before rebuilding the programme site when presentation inputs change.

## What is published

| File | Contents |
|---|---|
| `showcase.json` | Only aggregate 20-bin statistics, counts, pointwise event-bootstrap intervals, frozen headline and input hashes |
| `index.html` | Same aggregates embedded for offline use; static 7-day chart/table without JavaScript |
| `kit/`, `style.css`, `showcase.js` | Local styles and dependency-free SVG 3D renderer |
| `files/` | Existing PDF, frozen research text and relevant Python source; no raw market panel |

3D uses an orthographic projection of mean price × discrete horizon × observed YES frequency. It never interpolates between horizons. Planes are equally spaced for readability, not proportional to elapsed days. Sparse-bin resamples without observations are omitted; valid resample counts are exposed in the inspector and JSON. Degenerate intervals do not imply certainty.

Tests: `.venv/Scripts/python -m pytest tests -q`. The real-panel export test checks all horizons/categories, independently reproduces primary intervals and verifies input hashes. Research preregistration, panel and result files are read only.

The [post-hoc rigor audit](files/rigor_audit.md) records split overlap and corrects limitations in the frozen historical note. The historic test has already been opened; further analysis is exploratory.

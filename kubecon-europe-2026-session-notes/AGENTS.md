# KubeCon Europe 2026 archive

This project is the standalone MaterialX documentation archive. Run commands
from this directory. The 411 session Markdown files contain AI-generated summaries and source links.
Keep transcripts out of this public edition. The preview runs independently.

## Run and build

- Use Python 3.10 or later and `uv`. Dependencies are pinned in `uv.lock`.
- Start the preview with `uv run --locked mkdocs serve`. Open
  `http://127.0.0.1:8767/`. To use another port, pass
  `--dev-addr 127.0.0.1:8768`.
- Run `uv run --locked mkdocs build --strict` to validate the archive and
  generate the static site in `site/`.

## Source files

- `mkdocs.yml` configures the `materialx` theme, navigation, and build hook.
- `docs/index.md` contains the home page and content rights notice.
  `docs/sessions.md` is the session catalog.
- `docs/sessions/<video-id>.md` holds each session. Preserve the video ID,
  source link and AI attribution when editing content.
- `technology_graph.py` reads each session's `Related technologies` section
  and generates the heat map, technology directory, related-session links,
  and GraphML download during the build.
- `docs/assets/archive.css` styles the archive.
  `docs/assets/technology-map.js` handles heat-map selection.

Edit these sources and rebuild `site/`. Restart the preview after changing the
Python build hook so it loads the new code.

## Verify changes

Run the strict build. For UI or navigation changes, open `/sessions/`,
`/sessions/hpwJs1DJAo4/`, and `/technologies/` in the preview. Check that the
YouTube icon opens the source recording and selecting a heat-map cell reveals
the links for the matching talks.

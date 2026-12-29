# tarekziade.github.io

## Front page thumbnails and LinkedIn links

GitHub Pages can't call an LLM, so both are made on the laptop and committed.

- `bin/thumbs.py` crops the first image of each post, or asks the local Qwen4 for a drawing when there is none. The pre-commit hook runs it. In a new clone: `git config core.hooksPath .githooks`. To redraw one: `bin/thumbs.py --redo part-of-the-file-name`.
- `bin/linkedin.py add part-of-the-file-name URL LIKES` adds the LinkedIn badge to a post, and `likes` updates the count. `import Shares.csv` finds past posts in LinkedIn's data export.

# Ziqian's personal site

A small static home for notes, ideas, and experiments. The site starts with empty collections; nothing from the old portfolio is included in the build.

Start with [EDITING_GUIDE.md](EDITING_GUIDE.md) for adding content and changing the homepage.

## Local preview

```bash
python3 build.py
python3 -m http.server 8000 --directory dist
```

Open `http://localhost:8000`.

The build publishes only `dist/`. The GitHub Pages workflow on `main` rebuilds and publishes the site after content changes.

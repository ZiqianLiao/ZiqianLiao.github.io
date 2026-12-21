# Ziqian's personal site

A small, static home for personal notes, ideas, and experiments.

## Local preview

```bash
python -m pip install -r requirements.txt
python build.py
python -m http.server 8000 --directory dist
```

Open `http://localhost:8000`.

## Add a note

Create a Markdown file in `site/notes/` with this header:

```md
---
title: A question worth keeping
date: 2026-12-21
topic: AI & tools
summary: A short description for the index page.
status: Working note
---

Your note goes here.
```

The filename becomes its URL under `/notes/`. The site build only publishes files in `dist/`, leaving the old portfolio files out of the new deployment. No work or academic projects are imported automatically.

"""Build a small static personal site from Markdown notes."""

from datetime import date
from html import escape
from pathlib import Path
import shutil

import markdown


ROOT = Path(__file__).parent
SOURCE = ROOT / "site"
OUTPUT = ROOT / "dist"


def read_note(path):
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        raise ValueError(f"Missing metadata in {path}")
    _, header, body = raw.split("---\n", 2)
    data = {}
    for line in header.splitlines():
        key, separator, value = line.partition(":")
        if separator:
            data[key.strip()] = value.strip()
    for key in ("title", "date", "topic", "summary", "status"):
        if not data.get(key):
            raise ValueError(f"Missing {key} in {path}")
    date.fromisoformat(data["date"])
    data["slug"] = path.stem
    data["body"] = markdown.markdown(body, extensions=["fenced_code", "tables"])
    return data


def layout(title, description, active, body):
    links = [("Home", "/"), ("Notes", "/notes/"), ("Experiments", "/experiments/"), ("About", "/about/")]
    nav = "".join(
        f'<a href="{url}"{(" aria-current=page" if active == label else "")}>{label}</a>'
        for label, url in links
    )
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f7f5f0">
  <meta name="description" content="{escape(description, quote=True)}">
  <title>{escape(title)} · Ziqian Liao</title>
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/assets/site.css">
</head>
<body>
  <div class="shell">
    <header class="nav"><a class="wordmark" href="/">ziqian<span>.</span></a><nav class="nav-links" aria-label="Main navigation">{nav}</nav></header>
    <main id="main">{body}</main>
    <footer class="footer"><span>© {date.today().year} Ziqian Liao · A place to make and think in public.</span><span>Built with curiosity. <a href="https://github.com/ZiqianLiao">GitHub ↗</a></span></footer>
  </div>
</body>
</html>'''


def write_page(path, html):
    target = OUTPUT / path / "index.html" if path else OUTPUT / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")


def note_row(note):
    return f'''<a class="list-item" href="/notes/{note['slug']}/">
      <span class="meta">{escape(note['date'])}</span>
      <strong>{escape(note['title'])}</strong>
      <span class="end">{escape(note['topic'])} ↗</span>
    </a>'''


def page_intro(label, title, description):
    return f'''<div class="page-intro"><span class="eyebrow">{escape(label)}</span><h1 class="page-title">{title}</h1><p>{escape(description)}</p></div>'''


def build():
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    shutil.copytree(SOURCE / "assets", OUTPUT / "assets")
    notes = [read_note(path) for path in (SOURCE / "notes").glob("*.md")]
    notes.sort(key=lambda note: (note["date"], note["title"]), reverse=True)

    home = f'''
    <section class="hero"><div><span class="eyebrow">A PERSONAL SPACE / IDEAS IN PROGRESS</span>
      <h1>Thinking out loud.<br><em>Making things.</em></h1>
      <p>Hi, I’m Ziqian. This is a small home for questions I’m following, things I’m learning, and little experiments I’m making along the way.</p>
      <a class="arrow-link" href="/notes/">Read the notes <span>→</span></a></div>
      <aside class="hero-aside"><span class="section-label">CURRENTLY CURIOUS ABOUT</span><p>AI tools that feel useful · product ideas · learning in public · small experiments</p></aside></section>
    <section class="section"><div class="section-head"><h2>Browse the space</h2><span class="section-label">01 / 02</span></div>
      <div class="split"><a class="feature blue" href="/notes/"><div class="feature-top"><span class="kicker">COLLECTED THOUGHTS</span><span>✳</span></div>
        <div><h3>Notes & ideas</h3><p>Questions, reading notes, and ideas in various stages of becoming.</p></div><div class="feature-bottom"><span class="kicker">OPEN THE NOTEBOOK</span><span>↗</span></div></a>
      <a class="feature" href="/experiments/"><div class="feature-top"><span class="kicker">THINGS IN THE MAKING</span><span>◌</span></div>
        <div><h3>Experiments</h3><p>Small side projects and prototypes, collected as they take shape.</p></div><div class="feature-bottom"><span class="kicker">EXPLORE THE WORKBENCH</span><span>↗</span></div></a></div></section>
    <section class="section"><div class="section-head"><h2>Recent notes</h2><span class="section-label">A FEW STARTING POINTS</span></div>
      <div class="list">{''.join(note_row(note) for note in notes[:3])}</div><a class="arrow-link" href="/notes/">All notes <span>→</span></a></section>'''
    write_page("", layout("Home", "Ideas, notes, and experiments by Ziqian Liao.", "Home", home))

    notes_index = page_intro("THE NOTEBOOK", "Notes, ideas, and <i>open questions.</i>", "A place for reading notes, loose thoughts, and questions that are still taking shape.")
    notes_index += f'<section class="page-content"><div class="list">{"".join(note_row(note) for note in notes)}</div></section>'
    write_page("notes", layout("Notes", "Reading notes and ideas in progress.", "Notes", notes_index))

    for note in notes:
        detail = f'''<div class="note-header"><span class="eyebrow">{escape(note['topic'])} / {escape(note['status'])} / {escape(note['date'])}</span>
          <h1>{escape(note['title'])}</h1><p class="summary">{escape(note['summary'])}</p></div>
          <article class="prose">{note['body']}</article><a class="arrow-link" href="/notes/">← Back to notes</a>'''
        write_page(f"notes/{note['slug']}", layout(note["title"], note["summary"], "Notes", detail))

    experiments = page_intro("THE WORKBENCH", "Small things, <i>made curious.</i>", "A home for independent side projects and little product experiments. Each one can grow into a demo and a short write-up.")
    experiments += '''<section class="page-content"><div class="empty"><span class="eyebrow">IN PROGRESS</span><h2>The first experiment is on its way.</h2>
      <p>This page is ready for a project: what sparked it, what it does, what changed while making it, and a link to try it.</p></div></section>'''
    write_page("experiments", layout("Experiments", "Independent side projects and prototypes.", "Experiments", experiments))

    about = page_intro("ABOUT THIS SPACE", "Hello, I’m <i>Ziqian.</i>", "I use this site to collect personal interests: questions about AI and products, things I’m reading, and small ideas I want to try.")
    about += '''<section class="page-content"><div class="prose" style="margin-top:0"><p>I like the space between thinking and making. Some ideas will become little tools; others will stay as notes while I work out what I think.</p>
      <p>This is an evolving collection, not a finished catalogue. You can follow along through the <a href="/notes/">notes</a> or see what’s taking shape in <a href="/experiments/">experiments</a>.</p></div></section>'''
    write_page("about", layout("About", "About Ziqian and this personal site.", "About", about))
    (OUTPUT / ".nojekyll").touch()
    print(f"Built {len(notes)} notes and 4 main pages in {OUTPUT}")


if __name__ == "__main__":
    build()

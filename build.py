"""Build a small static personal site from Markdown notes."""

from datetime import date
from html import escape
from pathlib import Path
import json
import re
import shutil


ROOT = Path(__file__).parent
SOURCE = ROOT / "site"
OUTPUT = ROOT / "dist"


def inline(text):
    text = escape(text)
    url = r"((?:https?://|/assets/)[^\s)\"']+)"
    text = re.sub(r"!\[([^\]]*)\]\(" + url + r"\)", r'<img src="\2" alt="\1">', text)
    text = re.sub(r"\[([^\]]+)\]\(" + url + r"\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def render_markdown(source):
    """Render the small Markdown subset used by this site's notes."""
    blocks = []
    paragraph = []
    list_kind = None
    code = []
    in_code = False

    def flush_paragraph():
        if paragraph:
            blocks.append(f'<p>{inline(" ".join(paragraph))}</p>')
            paragraph.clear()

    def close_list():
        nonlocal list_kind
        if list_kind:
            blocks.append(f'</{list_kind}>')
            list_kind = None

    for line in source.splitlines() + [""]:
        if line.startswith("```"):
            flush_paragraph()
            close_list()
            if in_code:
                blocks.append(f'<pre><code>{escape(chr(10).join(code))}</code></pre>')
                code = []
            in_code = not in_code
            continue
        if in_code:
            code.append(line)
            continue
        if not line.strip():
            flush_paragraph()
            close_list()
            continue
        heading = re.match(r"^(#{2,3})\s+(.+)$", line)
        item = re.match(r"^(?:([-*])|(\d+\.))\s+(.+)$", line)
        if heading:
            flush_paragraph()
            close_list()
            level = len(heading.group(1))
            blocks.append(f'<h{level}>{inline(heading.group(2))}</h{level}>')
        elif item:
            flush_paragraph()
            kind = "ol" if item.group(2) else "ul"
            if list_kind != kind:
                close_list()
                blocks.append(f'<{kind}>')
                list_kind = kind
            blocks.append(f'<li>{inline(item.group(3))}</li>')
        else:
            close_list()
            paragraph.append(line.strip())
    if in_code:
        raise ValueError("Unclosed code fence in note")
    return "\n".join(blocks)


def read_entry(path, required):
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n") or "---\n" not in raw[4:]:
        raise ValueError(f"Missing opening or closing --- in {path}")
    _, header, body = raw.split("---\n", 2)
    data = {}
    for line in header.splitlines():
        key, separator, value = line.partition(":")
        if separator:
            data[key.strip()] = value.strip()
    for key in required:
        if not data.get(key):
            raise ValueError(f"Missing {key} in {path}")
    date.fromisoformat(data["date"])
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", path.stem):
        raise ValueError(f"Use a lowercase-hyphen filename: {path}")
    data["slug"] = path.stem
    data["body"] = render_markdown(body)
    return data


def read_collection(folder, required):
    entries = [read_entry(path, required) for path in (SOURCE / folder).glob("*.md")]
    return sorted(entries, key=lambda item: (item["date"], item["title"]), reverse=True)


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
  <meta name="theme-color" content="#f2f0e8">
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


def empty_state(title, description):
    return f'<div class="empty"><span class="eyebrow">COMING INTO FOCUS</span><h2>{escape(title)}</h2><p>{escape(description)}</p></div>'


def project_card(project):
    return f'''<a class="project-preview" href="/experiments/{project['slug']}/"><div class="project-copy">
      <span class="eyebrow">{escape(project['category'])} / {escape(project['status'])}</span>
      <h2>{escape(project['title'])} <span aria-hidden="true">↗</span></h2><p>{escape(project['summary'])}</p>
      <span class="project-cta">OPEN THE EXPERIMENT →</span></div>
      <div class="preview-art" aria-hidden="true"><div class="preview-window"><span>EXPERIMENT / {escape(project['date'][:4])}</span>
      <div class="preview-lines"><i></i><i></i><i></i></div><div class="preview-question">{escape(project['title'])}</div><div class="preview-dot">✳</div></div></div></a>'''


def optional_link(entry, key, label):
    url = entry.get(key, "")
    if not url:
        return ""
    if not (url.startswith("https://") or (key == "demo_url" and url.startswith("/demos/"))):
        raise ValueError(f"{key} must be https:// or /demos/ in {entry['slug']}")
    return f'<a class="arrow-link" href="{escape(url, quote=True)}">{label} <span>↗</span></a>'


def build():
    content = json.loads((SOURCE / "home.json").read_text(encoding="utf-8"))
    for field in ("eyebrow", "headline", "emphasis", "intro", "curious_label", "curious_text"):
        if not isinstance(content.get(field), str) or not content[field].strip():
            raise ValueError(f"Missing homepage text: {field}")
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    shutil.copytree(SOURCE / "assets", OUTPUT / "assets")
    if (SOURCE / "demos").exists():
        shutil.copytree(SOURCE / "demos", OUTPUT / "demos")
    notes = read_collection("notes", ("title", "date", "topic", "summary", "status"))
    experiments = read_collection("experiments", ("title", "date", "category", "summary", "status"))

    home = f'''
    <section class="hero"><div><span class="eyebrow">{escape(content['eyebrow'])}</span>
      <h1>{escape(content['headline'])}<br><em>{escape(content['emphasis'])}</em></h1>
      <p>{escape(content['intro'])}</p>
      <a class="arrow-link" href="/notes/">Read the notes <span>→</span></a></div>
      <aside class="hero-aside"><span class="section-label">{escape(content['curious_label'])}</span><p>{escape(content['curious_text'])}</p></aside></section>
    <section class="section"><div class="section-head"><h2>Browse the space</h2><span class="section-label">01 / 02</span></div>
      <div class="split"><a class="feature accent" href="/notes/"><div class="feature-top"><span class="kicker">COLLECTED THOUGHTS</span><span>✳</span></div>
        <div><h3>Notes & ideas</h3><p>Questions, reading notes, and ideas in various stages of becoming.</p></div><div class="feature-bottom"><span class="kicker">OPEN THE NOTEBOOK</span><span>↗</span></div></a>
      <a class="feature" href="/experiments/"><div class="feature-top"><span class="kicker">THINGS IN THE MAKING</span><span>◌</span></div>
        <div><h3>Experiments</h3><p>Small side projects and prototypes, collected as they take shape.</p></div><div class="feature-bottom"><span class="kicker">EXPLORE THE WORKBENCH</span><span>↗</span></div></a></div></section>'''
    if experiments:
        home += f'<section class="section"><div class="section-head"><h2>On the workbench</h2><span class="section-label">LATEST EXPERIMENT</span></div>{project_card(experiments[0])}</section>'
    if notes:
        home += f'<section class="section"><div class="section-head"><h2>Recent notes</h2><span class="section-label">A FEW STARTING POINTS</span></div><div class="list">{"".join(note_row(note) for note in notes[:3])}</div><a class="arrow-link" href="/notes/">All notes <span>→</span></a></section>'
    write_page("", layout("Home", "Ideas, notes, and experiments by Ziqian Liao.", "Home", home))

    notes_index = page_intro("THE NOTEBOOK", "Notes, ideas, and <i>open questions.</i>", "A place for reading notes, loose thoughts, and questions that are still taking shape.")
    note_list = '<div class="list">' + ''.join(note_row(note) for note in notes) + '</div>' if notes else empty_state("The notebook is open.", "The first note will appear here.")
    notes_index += f'<section class="page-content">{note_list}</section>'
    write_page("notes", layout("Notes", "Reading notes and ideas in progress.", "Notes", notes_index))

    for note in notes:
        detail = f'''<div class="note-header"><span class="eyebrow">{escape(note['topic'])} / {escape(note['status'])} / {escape(note['date'])}</span>
          <h1>{escape(note['title'])}</h1><p class="summary">{escape(note['summary'])}</p></div>
          <article class="prose">{note['body']}</article><a class="arrow-link" href="/notes/">← Back to notes</a>'''
        write_page(f"notes/{note['slug']}", layout(note["title"], note["summary"], "Notes", detail))

    experiments_index = page_intro('THE WORKBENCH', 'Small things, <i>made curious.</i>', 'Independent side projects and product sketches. This is where ideas get a first, imperfect test.')
    if experiments:
        experiments_index += '<section class="page-content"><div class="project-list">' + ''.join(project_card(project) for project in experiments) + '</div></section>'
    else:
        experiments_index += f'<section class="page-content">{empty_state("A space for small experiments.", "The first project will appear here when it is ready.")}</section>'
    write_page('experiments', layout('Experiments', 'Independent side projects and prototypes.', 'Experiments', experiments_index))
    for project in experiments:
        actions = optional_link(project, 'demo_url', 'Try the demo') + optional_link(project, 'repo_url', 'View the code')
        detail = f'''<div class="note-header"><span class="eyebrow">{escape(project['category'])} / {escape(project['status'])} / {escape(project['date'])}</span>
          <h1>{escape(project['title'])}</h1><p class="summary">{escape(project['summary'])}</p><div class="experiment-actions">{actions}</div></div>
          <article class="prose">{project['body']}</article><a class="arrow-link" href="/experiments/">← All experiments</a>'''
        write_page(f"experiments/{project['slug']}", layout(project['title'], project['summary'], 'Experiments', detail))

    about = page_intro("ABOUT THIS SPACE", "Hello, I’m <i>Ziqian.</i>", "I use this site to collect personal interests: questions about AI and products, things I’m reading, and small ideas I want to try.")
    about += '''<section class="page-content"><div class="prose" style="margin-top:0"><p>I like the space between thinking and making. Some ideas will become little tools; others will stay as notes while I work out what I think.</p>
      <p>This is an evolving collection, not a finished catalogue. You can follow along through the <a href="/notes/">notes</a> or see what’s taking shape in <a href="/experiments/">experiments</a>.</p></div></section>'''
    write_page("about", layout("About", "About Ziqian and this personal site.", "About", about))
    (OUTPUT / ".nojekyll").touch()
    print(f"Built {len(notes)} notes, {len(experiments)} experiments, and 4 main pages in {OUTPUT}")


if __name__ == "__main__":
    build()

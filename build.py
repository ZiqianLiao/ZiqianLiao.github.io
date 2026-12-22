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


def cat(asleep=False):
    """The site's pixel cat. Eyes are cut out so the paper shows through."""
    return f'''<svg class="cat{" asleep" if asleep else ""}" viewBox="1 1 10 9" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true"><path d="M1 1h2v1H1zM9 1h2v1H9zM1 2h3v1H1zM8 2h3v1H8zM1 3h10v2H1zM1 5h3v2H1zM5 5h2v2H5zM8 5h3v2H8zM1 7h10v2H1zM2 9h2v1H2zM8 9h2v1H8z"/><path class="lids" d="M4 5h1v1H4zM7 5h1v1H7z"/></svg>'''


def layout(title, description, active, body, show_experiments):
    links = [("Notes", "/notes/"), ("Experiments", "/experiments/"), ("About", "/about/")]
    nav = "".join(
        f'<a href="{url}"{(" aria-current=page" if active == label else "")}>{label}</a>'
        for label, url in links
        if label != "Experiments" or show_experiments
    )
    page_title = "Ziqian Liao" if active == "Home" else f"{title} | Ziqian Liao"
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f3eedf">
  <meta name="description" content="{escape(description, quote=True)}">
  <title>{escape(page_title)}</title>
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="preload" href="/assets/fonts/bricolage-grotesque.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="/assets/site.css">
</head>
<body>
  <div class="shell">
    <header class="nav"><a class="wordmark" href="/" aria-label="Ziqian, home">ziqian<span>.</span></a><nav class="nav-links" aria-label="Main navigation">{nav}</nav></header>
    <main id="main">{body}</main>
    <footer class="footer"><span>© {date.today().year} Ziqian Liao</span><a href="https://github.com/ZiqianLiao">GitHub</a></footer>
  </div>
</body>
</html>'''


def write_page(path, html):
    target = OUTPUT / path / "index.html" if path else OUTPUT / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")


def show_date(value):
    day = date.fromisoformat(value)
    return f'<time datetime="{value}">{day.day} {day:%b %Y}</time>'


def entry_list(folder, entries):
    rows = "".join(
        f'''<a class="list-item" href="/{folder}/{entry['slug']}/"><strong>{escape(entry['title'])}</strong>{show_date(entry['date'])}<span class="summary">{escape(entry['summary'])}</span></a>'''
        for entry in entries
    )
    return f'<div class="list">{rows}</div>'


def page_head(title, asleep=False):
    return f'<div class="page-head"><h1>{escape(title)}</h1>{cat(asleep)}</div>'


def index_page(title, folder, entries, empty_text):
    content = entry_list(folder, entries) if entries else f'<p class="empty">{escape(empty_text)}</p>'
    return f'{page_head(title, asleep=not entries)}<section class="page-content">{content}</section>'


def entry_page(entry, kind, actions, back_url, back_label):
    return f'''<article class="entry"><header>
      <div class="entry-meta">{show_date(entry['date'])}<span>{escape(kind)}</span><span class="tag">{escape(entry['status'])}</span></div>
      <h1>{escape(entry['title'])}</h1><p class="summary">{escape(entry['summary'])}</p><div class="actions">{actions}</div></header>
      <div class="prose">{entry['body']}</div>
      <div class="entry-end"><a class="more" href="{back_url}">{back_label}</a>{cat()}</div></article>'''


def optional_link(entry, key, label):
    url = entry.get(key, "")
    if not url:
        return ""
    if not (url.startswith("https://") or (key == "demo_url" and url.startswith("/demos/"))):
        raise ValueError(f"{key} must be https:// or /demos/ in {entry['slug']}")
    return f'<a href="{escape(url, quote=True)}">{label}</a>'


def build():
    content = json.loads((SOURCE / "home.json").read_text(encoding="utf-8"))
    for field in ("headline", "intro"):
        if not isinstance(content.get(field), str) or not content[field].strip():
            raise ValueError(f"Missing homepage text: {field}")
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    shutil.copytree(SOURCE / "assets", OUTPUT / "assets")
    if (SOURCE / "demos").exists():
        shutil.copytree(SOURCE / "demos", OUTPUT / "demos")
    notes = read_collection("notes", ("title", "date", "topic", "summary", "status"))
    experiments = read_collection("experiments", ("title", "date", "category", "summary", "status"))

    def page(path, title, description, active, body):
        write_page(path, layout(title, description, active, body, bool(experiments)))

    home = f'''<section class="hero"><div class="hero-copy"><h1>{escape(content['headline'])}</h1><p>{escape(content['intro'])}</p></div>{cat()}</section>'''
    if notes:
        more = '<a class="more" href="/notes/">All notes</a>' if len(notes) > 5 else ""
        home += f'<section class="section"><h2>Notes</h2>{entry_list("notes", notes[:5])}{more}</section>'
    if experiments:
        more = '<a class="more" href="/experiments/">All experiments</a>' if len(experiments) > 3 else ""
        home += f'<section class="section"><h2>Experiments</h2>{entry_list("experiments", experiments[:3])}{more}</section>'
    page("", "Home", "Notes and experiments by Ziqian Liao.", "Home", home)

    page("notes", "Notes", "Notes on AI, products, and things Ziqian is reading.", "Notes",
         index_page("Notes", "notes", notes, "No notes yet. The first one is being written."))
    for note in notes:
        page(f"notes/{note['slug']}", note["title"], note["summary"], "Notes",
             entry_page(note, note["topic"], "", "/notes/", "All notes"))

    page("experiments", "Experiments", "Small side projects and prototypes.", "Experiments",
         index_page("Experiments", "experiments", experiments, "No experiments yet."))
    for project in experiments:
        actions = optional_link(project, "demo_url", "Try the demo") + optional_link(project, "repo_url", "View the code")
        page(f"experiments/{project['slug']}", project["title"], project["summary"], "Experiments",
             entry_page(project, project["category"], actions, "/experiments/", "All experiments"))

    about = page_head("About") + '''<section class="page-content"><div class="prose about">
      <p>I’m Ziqian. I use this site to keep questions about AI and products, notes on what I’m reading, and small ideas I want to try.</p>
      <p>Some of them turn into little tools. Others stay as notes while I work out what I think.</p></div></section>'''
    page("about", "About", "About Ziqian and this personal site.", "About", about)

    missing = page_head("Page not found", asleep=True) + '''<section class="page-content"><p class="empty">This address doesn’t lead anywhere. <a class="more" href="/">Go to the homepage</a></p></section>'''
    (OUTPUT / "404.html").write_text(layout("Page not found", "Page not found.", "", missing, bool(experiments)), encoding="utf-8")
    (OUTPUT / ".nojekyll").touch()
    print(f"Built {len(notes)} notes, {len(experiments)} experiments, and 4 main pages in {OUTPUT}")


if __name__ == "__main__":
    build()

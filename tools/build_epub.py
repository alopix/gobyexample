from html import escape
from pathlib import Path
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

PUBLIC = Path("public")
SITE_URL = "https://gobyexample.com/"


def find_example_pages():
    index = BeautifulSoup(
        (PUBLIC / "index.html").read_text(encoding="utf-8"),
        "html.parser",
    )
    found = []
    seen = set()

    for link in index.find_all("a", href=True):
        href = link["href"]
        path = urlparse(href).path.lstrip("/")

        if not path or path == "index.html":
            continue

        candidate = PUBLIC / path
        candidates = [candidate]
        if not candidate.suffix:
            candidates.append(candidate.with_suffix(".html"))

        for page in candidates:
            if page.is_file() and page not in seen:
                soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
                if soup.select_one(".example"):
                    found.append((page, urljoin(SITE_URL, href)))
                    seen.add(page)
                    break

    if not found:
        raise RuntimeError("No example pages found from public/index.html")

    return found


parts = [
    '<!doctype html>',
    '<html lang="en">',
    '<head><meta charset="utf-8"><title>Go by Example</title></head>',
    '<body>',
    '<div class="title-page">',
    '<h1>Go by Example</h1>',
    '<p>By Mark McGranaghan and Eli Bendersky.</p>',
    '<p>Licensed under CC BY 3.0.</p>',
    '</div>',
]

for page, source_url in find_example_pages():
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    example = soup.select_one(".example")
    heading = example.find("h2")

    title = heading.get_text(" ", strip=True) if heading else page.stem
    title = re.sub(r"^Go by Example\s*:\s*", "", title)

    # Give each source page a section and a stable ID.
    slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        page.relative_to(PUBLIC).with_suffix("").as_posix().lower(),
    ).strip("-")

    parts.append(f'<section class="chapter" id="{escape(slug, quote=True)}">')
    parts.append(f"<h2>{escape(title)}</h2>")

    for row in example.select("table tr"):
        docs = row.find("td", class_="docs")
        code = row.find("td", class_="code")

        if docs:
            # Preserve inline markup, but resolve links against the original page.
            for anchor in docs.find_all("a", href=True):
                anchor["href"] = urljoin(source_url, anchor["href"])

            docs_html = "".join(str(child) for child in docs.contents).strip()
            if BeautifulSoup(docs_html, "html.parser").get_text(strip=True):
                parts.append(f'<div class="explanation">{docs_html}</div>')

        if code:
            cell = BeautifulSoup(str(code), "html.parser")
            for item in cell.select("a, img, button, script"):
                item.decompose()

            code_blocks = [
                pre.get_text().rstrip()
                for pre in cell.find_all("pre")
                if pre.get_text().strip()
            ]

            # One wrapper around all code fragments from this code cell.
            if code_blocks:
                parts.append('<div class="code-group">')
                for code_text in code_blocks:
                    parts.append(f"<pre><code>{escape(code_text)}</code></pre>")
                parts.append("</div>")

    parts.append("</section>")

parts.append("</body></html>")

(PUBLIC / "epub-book.html").write_text(
    "\n".join(parts),
    encoding="utf-8",
)

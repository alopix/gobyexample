from html import escape
from pathlib import Path
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

PUBLIC = Path("public")


def find_example_pages():
    index = BeautifulSoup((PUBLIC / "index.html").read_text(), "html.parser")
    found = []
    seen = set()

    for link in index.find_all("a", href=True):
        path = urlparse(link["href"]).path.lstrip("/")
        if not path or path == "index.html":
            continue

        candidate = PUBLIC / path
        candidates = [candidate]
        if not candidate.suffix:
            candidates.append(candidate.with_suffix(".html"))

        for page in candidates:
            if page.is_file() and page not in seen:
                soup = BeautifulSoup(page.read_text(), "html.parser")
                if soup.select_one(".example"):
                    found.append(page)
                    seen.add(page)
                    break

    if not found:
        raise RuntimeError("No example pages found from public/index.html")
    return found


parts = [
    '<!doctype html><html><head><meta charset="utf-8">',
    '<title>Go by Example</title></head><body>',
    "<h1>Go by Example</h1>",
    "<p>By Mark McGranaghan. Licensed under CC BY 3.0.</p>",
]

for page in find_example_pages():
    soup = BeautifulSoup(page.read_text(), "html.parser")
    example = soup.select_one(".example")
    heading = example.find("h2")
    title = heading.get_text(" ", strip=True) if heading else page.stem
    title = re.sub(r"^Go by Example\s*:\s*", "", title)

    parts.append(f"<h2>{escape(title)}</h2>")

    for row in example.select("table tr"):
        docs = row.find("td", class_="docs")
        code = row.find("td", class_="code")

        if docs:
            # Keep the explanation and its inline links/formatting.
            text = "".join(str(child) for child in docs.contents).strip()
            if BeautifulSoup(text, "html.parser").get_text(strip=True):
                parts.append(f'<div class="explanation">{text}</div>')

        if code:
            # Remove website controls, then emit the code in reading order.
            cell = BeautifulSoup(str(code), "html.parser")
            for item in cell.select("a, img, button, script"):
                item.decompose()

            for pre in cell.find_all("pre"):
                code_text = pre.get_text()
                if code_text.strip():
                    parts.append(f"<pre><code>{escape(code_text.rstrip())}</code></pre>")

parts.append("</body></html>")
(PUBLIC / "epub-book.html").write_text("\n".join(parts))

"""Verify local resources and HTML fragments in the assembled Pages site."""
from html.parser import HTMLParser
from pathlib import Path
import sys
from urllib.parse import unquote, urlsplit


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.anchors.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.anchors.add(attrs["name"])
        target = attrs.get("href") if tag in {"a", "link"} else attrs.get("src")
        if target:
            self.links.append(target)


def check_site(root):
    if not (root / "index.html").is_file():
        return ["The assembled site has no index.html"]
    pages = {}
    for path in sorted(root.rglob("*.html")):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        pages[path.resolve()] = page

    errors = []
    for source, page in pages.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            if not url.path:
                target = source
            elif url.path.startswith("/"):
                target = root / unquote(url.path).lstrip("/")
            else:
                target = source.parent / unquote(url.path)
            target = target.resolve()
            if target.is_dir():
                target = target / "index.html"
            location = f"{source.relative_to(root)}: {link}"
            if not target.is_relative_to(root) or not target.is_file():
                errors.append(f"{location} points to a missing site resource")
            elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].anchors:
                errors.append(f"{location} points to a missing HTML anchor")
    return errors


if __name__ == "__main__":
    failures = check_site(Path(sys.argv[1]).resolve())
    if failures:
        raise SystemExit("\n".join(failures))
    print("All local HTML resources and anchor targets exist")

"""Check local CSS and page links in the assembled Pages artifact."""
from html.parser import HTMLParser
from pathlib import Path
import sys
from urllib.parse import urlsplit, unquote

root = Path(sys.argv[1]).resolve()
errors = []
class Links(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        target = attrs.get('href') if tag in {'a', 'link'} else attrs.get('src')
        if not target:
            return
        url = urlsplit(target)
        if url.scheme or url.netloc or not url.path:
            return
        path = root / unquote(url.path).lstrip('/') if url.path.startswith('/') else current.parent / unquote(url.path)
        if not path.exists():
            errors.append(f'{current.relative_to(root)}: {target}')
for current in root.rglob('*.html'):
    Links().feed(current.read_text())
if errors:
    raise SystemExit('\n'.join(errors))
print('All local HTML resource targets exist')

#!/usr/bin/env python3
"""Check portfolio links: python3 scripts/check_links.py [--external].
External endpoints may block automated checks; those are reported as unverified.
"""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote, urljoin
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://imhannanz.github.io/"
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=set(); self.links=set()
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if a.get("id"): self.ids.add(a["id"])
        for key in ("href","src"):
            if a.get(key): self.links.add(a[key])
        if tag=="meta" and a.get("property")=="og:image": self.links.add(a.get("content",""))
pages={}
for page in ROOT.glob("*.html"):
    parser=Parser(); parser.feed(page.read_text(encoding="utf-8")); pages[page.name]=parser
args=argparse.ArgumentParser(); args.add_argument("--external",action="store_true"); opts=args.parse_args()
bad=[]; external=set(); count=0
for name, parser in pages.items():
    for link in sorted(parser.links):
        if not link or link.startswith(("data:","mailto:","tel:","about:","javascript:")): continue
        parts=urlsplit(urljoin(BASE+name,link))
        if parts.netloc!="imhannanz.github.io":
            if parts.scheme in ("http","https"): external.add(link)
            continue
        path=unquote(parts.path).lstrip("/") or "index.html"
        if path.endswith("/"): path+="index.html"
        count+=1
        if not (ROOT/path).is_file(): bad.append(f"{name}: missing {link}")
        elif parts.fragment and path in pages and unquote(parts.fragment) not in pages[path].ids: bad.append(f"{name}: missing anchor {link}")
print(f"Checked {count} internal references; {len(bad)} failures.")
for issue in bad: print(issue)
if opts.external:
    for link in sorted(external):
        try:
            with urlopen(Request(link,headers={"User-Agent":"Mozilla/5.0"}),timeout=12) as response:
                print(f"HTTP {response.status}: {link}")
        except HTTPError as e:
            print(f"UNVERIFIED HTTP {e.code}: {link}")
        except (URLError,TimeoutError) as e:
            print(f"UNVERIFIED: {link} ({e})")
else: print(f"{len(external)} external references; use --external to check.")
raise SystemExit(bool(bad))

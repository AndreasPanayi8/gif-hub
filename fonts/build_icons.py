#!/usr/bin/env python3
"""Rebuild the icon fonts after adding a new Font Awesome icon to index.html.

The site ships only the icons it uses (about 5 KB instead of 250 KB), so a new
`fa-...` class shows nothing until this has been run:

    python3 fonts/build_icons.py      (needs: pip install fonttools brotli)

It finds every fa-* name in index.html, downloads Font Awesome Free, cuts the fonts
down to those icons and rewrites the CSS between the "icons:start/end" markers.
"""
import re, subprocess, sys, tempfile, urllib.request
from pathlib import Path

CDN = "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/"
FONTS = Path(__file__).resolve().parent
PAGE = FONTS.parent / "index.html"
START, END = "/* icons:start */", "/* icons:end */"


def get(url):
    return urllib.request.urlopen(url, timeout=30).read()


page = PAGE.read_text(encoding="utf-8")
head, rest = page.split(START)
_, tail = rest.split(END)
used = set(re.findall(r"\bfa-[a-z0-9-]+", head + tail))

rules, codes, found = [], set(), set()
for m in re.finditer(r'([^{}]*:before)\{content:"\\([0-9a-f]+)"\}', get(CDN + "css/all.min.css").decode()):
    names = [s.split(":")[0].lstrip(".") for s in m.group(1).split(",")]
    names = [n for n in names if n in used]
    if names:
        rules.append(",".join(f".{n}::before" for n in names) + '{content:"\\%s"}' % m.group(2))
        codes.add(m.group(2))
        found.update(names)

with tempfile.TemporaryDirectory() as tmp:
    for source, target in (("fa-solid-900", "icons-solid"), ("fa-brands-400", "icons-brands")):
        full = Path(tmp) / f"{source}.woff2"
        full.write_bytes(get(f"{CDN}webfonts/{source}.woff2"))
        subprocess.run([sys.executable, "-m", "fontTools.subset", str(full), "--flavor=woff2",
                        "--unicodes=" + ",".join(sorted(codes)),
                        f"--output-file={FONTS / target}.woff2"], check=True)

css = "\n  ".join(sorted(rules))
PAGE.write_text(f"{head}{START}\n  {css}\n  {END}{tail}", encoding="utf-8")
print(f"{len(found)} icons built.")
if used - found:
    print("Not in Font Awesome Free:", ", ".join(sorted(used - found)))

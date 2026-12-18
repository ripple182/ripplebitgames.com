"""Write every translated page from its English page and translations/<code>.po.

    python tools/i18n/build.py           # write the pages
    python tools/i18n/build.py --check   # exit 1 when a page differs from what it would write

A string with no translation shows its English. A translation marked fuzzy
(seeded from the old page, not yet redone by lingo) is used until lingo
translates it again. A translation whose tags or {placeholders} differ from its
English is refused (exit 1) and the English is used in its place.

The 404 page is one file for every language: its script's table is written
from the .po files; the rest of it is English and edited by hand."""

from __future__ import annotations

import json
import re
import sys

import pages as P

PLACEHOLDER = re.compile(r"\{[a-z]+\}")


def catalogue(code: str) -> dict[tuple, str]:
    path = P.TRANSLATIONS / f"{code}.po"
    if not path.exists():
        return {}
    return {(m.msgctxt, m.msgid): m.msgstr for m in P.load_po(path) if m.msgstr}


def usable(msgid: str, text: str) -> bool:
    return P.tag_list(text) == P.tag_list(msgid) and sorted(PLACEHOLDER.findall(text)) == sorted(PLACEHOLDER.findall(msgid))


def build_page(page: P.Page, code: str, cat: dict, problems: list) -> str:
    src = P.frame(page, code)
    vals = P.values(page, code)
    out, cur = [], 0
    for seg in P.segments(src):
        msgid, tags = P.msg_text(src, seg)
        text = cat.get((P.context(page, seg), msgid), "")
        if text and not usable(msgid, text):
            problems.append(f"{code} {P.context(page, seg)}: tags or placeholders differ from the English: {text!r}")
            text = ""
        out.append(src[cur:seg.s0])
        out.append(P.to_html(text or msgid, seg, tags))
        cur = seg.s1
    out.append(src[cur:])
    text = "".join(out)
    for name, value in vals.items():
        text = text.replace("{" + name + "}", value)
    return text


def build_404(cats: dict[str, dict]) -> str:
    src = P.read(P.NOT_FOUND)
    match = re.search(r"( *)var T = (\{.*?\n\s*\});", src, re.S)
    english = json.loads(match.group(2))["en"]
    indent = match.group(1)
    table = {"en": english}
    for code in P.LANGS:
        row = {"lang": P.HTML_LANG[code]}
        for key in ("title", "h1", "p", "card"):
            row[key] = cats[code].get((f"404/{key}", english[key]), "") or english[key]
        table[code] = row
    # The table's own layout: one-space steps under the "var T" line, as written by hand in #7.
    body = json.dumps(table, ensure_ascii=False, indent=1).split("\n")
    body = [body[0]] + [indent + line for line in body[1:]]
    return src[:match.start(2)] + "\n".join(body) + src[match.end(2):]


def outputs() -> tuple[dict, list]:
    cats = {code: catalogue(code) for code in P.LANGS}
    problems: list[str] = []
    pages = {}
    for page in P.PAGES:
        for code in P.LANGS:
            pages[page.target(code)] = build_page(page, code, cats[code], problems)
    pages[P.NOT_FOUND] = build_404(cats)
    return pages, problems


def main(argv: list[str]) -> int:
    pages, problems = outputs()
    for line in problems:
        print("refused:", line)
    if "--check" in argv:
        stale = [path for path, text in pages.items() if not path.exists() or P.read(path) != text]
        for path in stale:
            print("out of date:", path.relative_to(P.ROOT))
        if stale:
            print("run python tools/i18n/build.py")
        return 1 if stale or problems else 0
    changed = 0
    for path, text in pages.items():
        if not path.exists() or P.read(path) != text:
            P.write(path, text)
            changed += 1
    print(f"{len(pages)} pages, {changed} written")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

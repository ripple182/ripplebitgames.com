"""Write translations/messages.pot from the English pages (lingo never extracts).

    python tools/i18n/extract.py           # write it
    python tools/i18n/extract.py --check   # exit 1 when it is out of date

One entry per string of each page in pages.PAGES, plus the 404 page's four.
msgctxt is "<page>/<role>" (role: the element, or element@attribute); the
same English with the same msgctxt is one entry. The #. note says where the
string shows."""

from __future__ import annotations

import math
import re
import sys

import pages as P

HEADER = ["Project-Id-Version: ripplebitgames.com", "MIME-Version: 1.0", "Content-Type: text/plain; charset=UTF-8",
          "Content-Transfer-Encoding: 8bit"]
SITE_NAME = "ripplebitgames.com"
PREAMBLE = ("# The website's strings, for lingo (lingo.toml). Written by tools/i18n/extract.py from the English\n"
            "# pages: edit the pages, not this file.\n")


def room(text: str) -> str:
    # lingo's own limit (1.6 times the English) is for game buttons; web text wraps, so it gets
    # 2.5 times, never under 30. lingo reads "max N" in the note.
    return f"Web text that wraps: max {max(30, math.ceil(len(text) * 2.5))} characters."


def page_msgs(page: P.Page) -> list[P.Msg]:
    english = P.read(page.source)
    seen: list[tuple] = []
    for code in P.LANGS:
        src = P.frame(page, code, english)
        found = [(P.context(page, seg), P.msg_text(src, seg)[0]) for seg in P.segments(src)]
        if seen and found != seen:
            sys.exit(f"{page.url}: the strings differ between languages ({code}); fix pages.frame")
        seen = found
    shown_in_english = {P.msg_text(english, seg)[0] for seg in P.segments(english)}
    src = P.frame(page, P.LANGS[0], english)
    msgs: dict[tuple, P.Msg] = {}
    for seg in P.segments(src):
        text = P.msg_text(src, seg)[0]
        key = (P.context(page, seg), text)
        if key in msgs:
            continue
        comments = [P.note(page.name, seg)]
        if text not in shown_in_english and "{" not in text:
            comments.append("Shown on the translated pages only (each language's own screenshots and clips).")
        if re.search(r"<[a-z]+\d*>", text):
            comments.append("Keep every tag (<a>, <a1>, <wbr>, ...) as it is, around the same words.")
        if "{size}" in text:
            comments.append("{size} is the zip file's size in megabytes.")
        if "{w}" in text:
            comments.append("{w} × {h} is the logo's size in pixels.")
        comments.append(room(text))
        msgs[key] = P.Msg(key[0], text, comments=comments, refs=[f"{SITE_NAME}{page.url}<lang>/"])
    return list(msgs.values())


def not_found_msgs() -> list[P.Msg]:
    src = P.read(P.NOT_FOUND)
    root = P.parse(src)
    out = []
    title = P.find(root, lambda el: el.tag == "title")
    body = P.nodes(title)[0]
    out.append(P.Msg("404/title", src[body.s0:body.s1],
                     comments=["On the 404 page (a page that does not exist): the page title (browser tab).",
                               room(src[body.s0:body.s1])]))
    for el_id, key in P.NOT_FOUND_IDS.items():
        el = P.find(root, lambda el: el.attrs.get("id") == el_id)
        text = src[el.s1:el.e0].strip()
        what = {"h1": "the heading", "p": "the line under it", "card": "the link to the game page, under the game's name"}[key]
        out.append(P.Msg(f"404/{key}", text,
                         comments=[f"On the 404 page (a page that does not exist): {what}. Plain text, no tags.", room(text)]))
    for msg in out:
        msg.refs = [f"{SITE_NAME}/404.html"]
    return out


def template() -> str:
    msgs = [m for page in P.PAGES for m in page_msgs(page)] + not_found_msgs()
    return P.dump_po(HEADER, msgs, PREAMBLE)


def main(argv: list[str]) -> int:
    text = template()
    if "--check" in argv:
        if not P.POT.exists() or P.read(P.POT) != text:
            print("translations/messages.pot is out of date: run python tools/i18n/extract.py, then lingo sync")
            return 1
        print("translations/messages.pot is up to date")
        return 0
    P.write(P.POT, text)
    print(f"wrote {P.POT.relative_to(P.ROOT)}: {text.count(chr(10) + 'msgctxt ')} strings")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

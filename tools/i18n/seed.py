"""One-time: fill translations/<code>.po from the translated pages already on the site.

    python tools/i18n/seed.py [--report report.json]

Run after extract.py, before lingo sync. Each translated page is cut the same way
as its English frame (pages.frame) and lined up with it string by string, so
nothing translated by hand before lingo is translated again. Writes every
language's .po (existing .po files are overwritten) and prints what could not be
lined up and which strings are still English. Kept in the repo as the record
of how the .po files were first made; after that, lingo owns them."""

from __future__ import annotations

import difflib
import json
import re
import sys

import pages as P

HEADER_TAIL = ["MIME-Version: 1.0", "Content-Type: text/plain; charset=UTF-8", "Content-Transfer-Encoding: 8bit"]


def placeholders_back(msgid: str, text: str, vals: dict[str, str]) -> str:
    """Turn the language's own values (the zip's size, the logo's size) back into {name}."""
    if "{w}" in msgid and "{h}" in msgid:
        text = text.replace(f'{vals["w"]} × {vals["h"]}', "{w} × {h}", 1)
    if "{size}" in msgid:
        text = re.sub(rf"(?<!\d){vals['size']}(?!\d)", "{size}", text, count=1)
    return text


def seed_page(page: P.Page, code: str, found: dict, report: dict):
    frame = P.frame(page, code)
    target = page.target(code)
    if not target.exists():
        report["no_page"].append(f"{code}: {target.relative_to(P.ROOT)}")
        return
    page_src = P.read(target)
    want, have = P.segments(frame), P.segments(page_src)
    vals = P.values(page, code)
    roles = lambda segs: [s.role for s in segs]
    matcher = difflib.SequenceMatcher(None, roles(want), roles(have), autojunk=False)
    for op, a0, a1, b0, b1 in matcher.get_opcodes():
        if op != "equal":
            report["unaligned"].append({"page": page.key, "language": code, "op": op,
                                        "english": [P.msg_text(frame, s)[0] for s in want[a0:a1]],
                                        "page_text": [P.msg_text(page_src, s)[0] for s in have[b0:b1]]})
            if op != "replace" or a1 - a0 != b1 - b0:
                continue
        for seg_e, seg_t in zip(want[a0:a1], have[b0:b1]):
            msgid = P.msg_text(frame, seg_e)[0]
            text = placeholders_back(msgid, P.msg_text(page_src, seg_t)[0], vals)
            key = (P.context(page, seg_e), msgid)
            if P.tag_list(text) != P.tag_list(msgid):
                report["tags_differ"].append({"language": code, "msgctxt": key[0], "msgid": msgid, "page_text": text})
                continue
            if key in found and found[key] != text:
                report["conflicts"].append({"language": code, "msgctxt": key[0], "msgid": msgid,
                                            "kept": found[key], "also": text})
                continue
            found[key] = text


def seed_404(code: str, found: dict):
    src = P.read(P.NOT_FOUND)
    table = re.search(r"var T = (\{.*?\n\s*\});", src, re.S)
    data = json.loads(table.group(1))
    english = data["en"]
    for key in ("title", "h1", "p", "card"):
        if code in data and data[code].get(key):
            found[(f"404/{key}", english[key])] = data[code][key]


def copies(template: list, found: dict) -> set:
    """Strings whose page text is the same as a longer English string's: a copy of that
    string's translation, not a translation of their own English (the home page's
    og:description repeats its meta description). Marked fuzzy: build.py still shows it,
    and lingo translate writes a real one."""
    by_text: dict[str, list] = {}
    for msg in template:
        text = found.get((msg.msgctxt, msg.msgid), "")
        if len(text) >= 30:
            by_text.setdefault(text, []).append(msg)
    out = set()
    for group in by_text.values():
        if len({m.msgid for m in group}) > 1:
            longest = max(len(m.msgid) for m in group)
            out |= {(m.msgctxt, m.msgid) for m in group if len(m.msgid) < longest}
    return out


def main(argv: list[str]) -> int:
    template = P.load_po(P.POT)
    report = {"no_page": [], "unaligned": [], "tags_differ": [], "conflicts": [], "still_english": {}, "missing": {}, "fuzzy": {}}
    for code in P.LANGS:
        found: dict = {}
        for page in P.PAGES:
            seed_page(page, code, found, report)
        seed_404(code, found)
        fuzzy = copies(template, found)
        report["fuzzy"][code] = [f"{c}: {m}" for c, m in sorted(fuzzy)]
        msgs = []
        for msg in template:
            text = found.get((msg.msgctxt, msg.msgid), "")
            if text and text == msg.msgid and len(re.findall(r"(?<![\w<])[a-z]{3,}\b", msg.msgid)) >= 2:
                # A sentence the page still shows in English: not translated yet.
                report["still_english"].setdefault(code, []).append(f"{msg.msgctxt}: {msg.msgid}")
                text = ""
            if not text:
                report["missing"].setdefault(code, []).append(f"{msg.msgctxt}: {msg.msgid}")
            flags = ["fuzzy"] if text and (msg.msgctxt, msg.msgid) in fuzzy else []
            msgs.append(P.Msg(msg.msgctxt, msg.msgid, text, list(msg.comments), flags))
        header = ["Project-Id-Version: ripplebitgames.com", f"Language: {code}"] + HEADER_TAIL
        P.write(P.TRANSLATIONS / f"{code}.po", P.dump_po(header, msgs))
    if "--report" in argv:
        out = argv[argv.index("--report") + 1]
        with open(out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    for name in ("no_page", "unaligned", "tags_differ", "conflicts"):
        print(f"{name}: {len(report[name])}")
    for code in P.LANGS:
        print(f"{code}: {len(template) - len(report['missing'].get(code, []))} of {len(template)} seeded, "
              f"{len(report['fuzzy'][code])} of them fuzzy")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

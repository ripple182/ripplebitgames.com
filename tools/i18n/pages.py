"""The website's translated pages: which pages, how a page is cut into
strings, and how a translated page is made from the English one.

The English page is the source. A translated page is the English page with
a few fixed changes (its `lang`, its address, links to the same language's
pages, the font for its script, and for the press kit its own media) and
every string replaced by its translation from `translations/<code>.po`.
extract.py, build.py and seed.py all use this file, so they cut a page the
same way.

No dependencies beyond the standard library."""

from __future__ import annotations

import html
import re
import struct
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
TRANSLATIONS = ROOT / "translations"
POT = TRANSLATIONS / "messages.pot"
SITE = "https://ripplebitgames.com"

# The same order as the language menu on every page.
LANGS = ["zh_CN", "ru", "es", "pt_BR", "de", "fr", "tr", "pl", "ko", "ja", "zh_TW", "it"]
HTML_LANG = {"zh_CN": "zh-Hans", "ru": "ru", "es": "es", "pt_BR": "pt-BR", "de": "de", "fr": "fr", "tr": "tr",
             "pl": "pl", "ko": "ko", "ja": "ja", "zh_TW": "zh-Hant", "it": "it"}
# Patrick Hand has no Cyrillic or CJK letters: these pages load a second Google font.
EXTRA_FONT = {"ru": "Pangolin", "zh_CN": "Noto+Sans+SC", "zh_TW": "Noto+Sans+TC", "ja": "Noto+Sans+JP",
              "ko": "Noto+Sans+KR"}


@dataclass
class Page:
    key: str            # the msgctxt prefix
    url: str            # the English page's path on the site
    name: str           # for the translator's note
    extra_font: bool = True   # load EXTRA_FONT on translated pages

    @property
    def source(self) -> Path:
        return DOCS / self.url.strip("/") / "index.html" if self.url != "/" else DOCS / "index.html"

    def target(self, code: str) -> Path:
        return DOCS / self.url.strip("/") / code / "index.html" if self.url != "/" else DOCS / code / "index.html"


# A new page: add it here, run extract.py, then lingo sync / translate / check, then build.py.
PAGES = [
    # The studio home was translated before the others (#7) without the second font; kept as it is.
    Page("home", "/", "the studio home page (RippleBitGames)", extra_font=False),
    Page("game", "/DoodleWizards/", "the Doodle Wizards game page"),
    Page("press", "/DoodleWizards/press/", "the Doodle Wizards press kit page"),
    Page("privacy", "/DoodleWizards/privacy/", "the Doodle Wizards privacy policy"),
]

# The 404 page holds every language in one file (a script picks one): its strings are the
# elements with these ids, and build.py writes their translations into the script's table.
NOT_FOUND = DOCS / "404.html"
NOT_FOUND_IDS = {"e-h1": "h1", "e-p": "p", "e-card": "card"}

# Words never translated: a string that is only one of these is left out of the template.
NAMES = {"RippleBitGames", "Godot", "TikTok", "YouTube", "Instagram", "X", "Bluesky", "r/DoodleWizards"}

INLINE = {"a", "abbr", "b", "br", "code", "em", "i", "kbd", "mark", "q", "s", "small", "span", "strong", "sub",
          "sup", "time", "u", "wbr"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
TEXT_ATTRS = ("alt", "aria-label", "title", "placeholder")
META_KEYS = {"description", "og:title", "og:description", "twitter:title", "twitter:description"}

ROLE_NOTE = {
    "title": "the page title (browser tab, search results)",
    "meta@description": "the meta description (search results)",
    "meta@og:title": "the title of a link preview on social media",
    "meta@og:description": "the text of a link preview on social media",
    "img@alt": "an image's alt text (read by screen readers)",
    "video@aria-label": "a video's label (read by screen readers)",
    "nav@aria-label": "the label of the language menu (read by screen readers)",
    "h1": "the page heading", "h2": "a section heading", "h3": "a heading",
    "p": "a paragraph", "li": "a list item", "th": "a fact sheet label", "td": "a fact sheet value",
    "a": "a link or button", "span": "a short line", "strong": "a bold name", "figcaption": "a caption under a clip or image",
    "footer": "a footer line",
}


# ---------------------------------------------------------------- parsing

@dataclass
class El:
    tag: str
    attrs: dict
    s0: int                 # start tag: [s0, s1)
    s1: int
    e0: int = -1            # end tag: [e0, e1); for a void element e0 = e1 = s1
    e1: int = -1
    children: list = field(default_factory=list)

    def cls(self) -> list[str]:
        return (self.attrs.get("class") or "").split()


@dataclass
class Text:
    s0: int
    s1: int


class _Parser(HTMLParser):
    def __init__(self, src: str):
        super().__init__(convert_charrefs=False)
        self.src = src
        self.lines = [0]
        for match in re.finditer("\n", src):
            self.lines.append(match.end())
        self.root = El("#root", {}, 0, 0)
        self.stack = [self.root]

    def _off(self) -> int:
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def _open(self, tag, attrs, void):
        start = self._off()
        raw = self.get_starttag_text()
        el = El(tag, {k: (v if v is not None else "") for k, v in attrs}, start, start + len(raw))
        self.stack[-1].children.append(el)
        if void or tag in VOID:
            el.e0 = el.e1 = el.s1
        else:
            self.stack.append(el)

    def handle_starttag(self, tag, attrs):
        self._open(tag, attrs, False)

    def handle_startendtag(self, tag, attrs):
        self._open(tag, attrs, True)

    def handle_endtag(self, tag):
        start = self._off()
        end = self.src.index(">", start) + 1
        while len(self.stack) > 1:
            el = self.stack.pop()
            if el.tag == tag:
                el.e0, el.e1 = start, end
                return
            el.e0 = el.e1 = start


def parse(src: str) -> El:
    parser = _Parser(src)
    parser.feed(src)
    parser.close()
    return parser.root


def nodes(el: El) -> list:
    """An element's children with the text between them."""
    out, cur = [], el.s1
    for child in el.children:
        if child.s0 > cur:
            out.append(Text(cur, child.s0))
        out.append(child)
        cur = child.e1
    if el.e0 > cur:
        out.append(Text(cur, el.e0))
    return out


def find(el: El, test) -> El | None:
    if test(el):
        return el
    for child in el.children:
        if (hit := find(child, test)) is not None:
            return hit
    return None


# ---------------------------------------------------------------- strings

@dataclass
class Seg:
    """One string of a page: src[s0:s1] is its text (an attribute's value, still escaped,
    or HTML with inline tags). `role` goes into its msgctxt, `where` into its note."""
    s0: int
    s1: int
    kind: str      # "text" or "attr"
    role: str
    where: str


def _all_inline(el: El) -> bool:
    return el.tag in INLINE and all(_all_inline(child) for child in el.children)


def _plain(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]*>", "", fragment)).strip()


def translatable(text: str) -> bool:
    plain = _plain(text)
    if not re.search(r"[^\W\d_]", plain):
        return False                     # no letters: numbers, a dot, a separator
    if plain in NAMES:
        return False
    if re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+|(https?://)?[\w-]+(\.[\w-]+)+(/\S*)?", plain, re.A):
        return False                     # a web or email address
    return True


def _describe(el: El) -> str:
    bits = el.tag
    if el.attrs.get("id"):
        bits += f'#{el.attrs["id"]}'
    if el.cls():
        bits += "." + ".".join(el.cls())
    return bits


def segments(src: str) -> list[Seg]:
    """The page's strings, in page order."""
    root = parse(src)
    out: list[Seg] = []

    def attr_segs(el: El, path: str):
        raw = src[el.s0:el.s1]
        names = list(TEXT_ATTRS)
        if el.tag == "meta":
            key = el.attrs.get("name") or el.attrs.get("property")
            if key not in META_KEYS:
                return
            names = ["content"]
        for name in names:
            if not el.attrs.get(name):
                continue
            match = re.search(r'\s%s="([^"]*)"' % re.escape(name), raw)
            if match is None or not translatable(html.unescape(match.group(1))):
                continue
            role = f"meta@{key}" if el.tag == "meta" else f"{el.tag}@{name}"
            out.append(Seg(el.s0 + match.start(1), el.s0 + match.end(1), "attr", role, path))

    def emit(items: list, parent: El, path: str):
        while items and isinstance(items[0], Text) and not src[items[0].s0:items[0].s1].strip():
            items.pop(0)
        while items and isinstance(items[-1], Text) and not src[items[-1].s0:items[-1].s1].strip():
            items.pop()
        if not items:
            return
        if len(items) == 1 and isinstance(items[0], El):
            walk(items[0], path)         # one inline element alone: its text is the string
            return
        s0 = items[0].s0
        s1 = items[-1].e1 if isinstance(items[-1], El) else items[-1].s1
        if translatable(src[s0:s1]):
            out.append(Seg(s0, s1, "text", parent.tag, path))

    def walk(el: El, path: str):
        path = f"{path} > {_describe(el)}" if path else _describe(el)
        if el.tag in ("script", "style"):
            return
        attr_segs(el, path)
        if el.tag == "nav" and "langs" in el.cls():
            return                       # the language menu: each language's own name
        if el.tag == "title":
            body = nodes(el)
            if body and translatable(src[body[0].s0:body[0].s1]):
                text = body[0]
                out.append(Seg(text.s0, text.s1, "text", "title", path))
            return
        items: list = []
        for node in nodes(el):
            if isinstance(node, Text):
                text = src[node.s0:node.s1]
                core = text.strip()
                if not core:
                    if "\n" in text:
                        emit(items, el, path)
                        items = []
                    else:
                        items.append(node)
                    continue
                lead = len(text) - len(text.lstrip())
                trail = len(text) - len(text.rstrip())
                if "\n" in text[:lead]:
                    emit(items, el, path)
                    items = []
                items.append(Text(node.s0 + lead, node.s1 - trail))
                if "\n" in text[len(text) - trail:]:
                    emit(items, el, path)
                    items = []
            elif _all_inline(node):
                items.append(node)
            else:
                emit(items, el, path)
                items = []
                walk(node, path)
        emit(items, el, path)

    for child in root.children:
        walk(child, "")
    return out


# Inline tags that carry attributes (a link's address) are shown to the translator without
# them: <a>, or <a1>, <a2> when a string holds several. build.py puts the attributes back.
_TAG = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)(\s[^>]*)?>")


def simplify(fragment: str) -> tuple[str, dict[str, str]]:
    """(the text with labels, {label: the full start tag})."""
    with_attrs = [m.group(2).lower() for m in _TAG.finditer(fragment) if not m.group(1) and m.group(3)]
    counts = {name: with_attrs.count(name) for name in with_attrs}
    seen: dict[str, int] = {}
    stacks: dict[str, list[str]] = {}
    tags: dict[str, str] = {}

    def swap(m):
        closing, name, attrs = m.group(1), m.group(2).lower(), m.group(3)
        if closing:
            stack = stacks.get(name)
            label = stack.pop() if stack else name
            return f"</{label}>"
        if not attrs:
            stacks.setdefault(name, []).append(name)
            return m.group(0)
        seen[name] = seen.get(name, 0) + 1
        label = name if counts[name] == 1 else f"{name}{seen[name]}"
        tags[label] = m.group(0)
        stacks.setdefault(name, []).append(label)
        return f"<{label}>"

    return _TAG.sub(swap, fragment), tags


def restore(text: str, tags: dict[str, str]) -> str:
    def swap(m):
        closing, label = m.group(1), m.group(2)
        if label in tags:
            return f"</{_TAG.match(tags[label]).group(2)}>" if closing else tags[label]
        return m.group(0)
    return _TAG.sub(swap, text)


def tag_list(text: str) -> list[str]:
    """The tags a string holds, for comparing a translation with its English."""
    return sorted(m.group(0) for m in _TAG.finditer(text))


def escape_attr(text: str) -> str:
    return html.escape(text, quote=False).replace('"', "&quot;")


def msg_text(src: str, seg: Seg) -> tuple[str, dict[str, str]]:
    """A string as it goes into the .po, and the tags to put back."""
    raw = src[seg.s0:seg.s1]
    if seg.kind == "attr":
        return html.unescape(raw), {}
    return simplify(raw)


def to_html(text: str, seg: Seg, tags: dict[str, str]) -> str:
    return escape_attr(text) if seg.kind == "attr" else restore(text, tags)


def note(page_name: str, seg: Seg) -> str:
    what = ROLE_NOTE.get(seg.role, f"text in <{seg.role}>")
    return f"On {page_name}: {what}. Element: {seg.where}."


# ---------------------------------------------------------------- the translated page's frame

def _png_size(path: Path) -> tuple[int, int]:
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def zip_mb(code: str) -> int:
    path = DOCS / "DoodleWizards" / "press" / code / f"doodle-wizards-presskit-{code}.zip"
    return max(1, round(path.stat().st_size / 1e6))


# Values that differ per language but are not words: a string holds them as {name}, and
# build.py writes the value in. seed.py turns the value back into {name}.
def values(page: Page, code: str) -> dict[str, str]:
    if page.key != "press":
        return {}
    img = DOCS / "DoodleWizards" / "press" / (f"{code}/img" if code in ZH_ART else "img")
    w, h = _png_size(img / "doodle_wizards_logo.png")
    return {"size": str(zip_mb(code)), "w": str(w), "h": str(h)}


ZH_ART = {"zh_CN", "zh_TW"}     # the logo and capsules with the Chinese name
PRESS_MEDIA = Path(__file__).with_name("press_media.html")


def _press(src: str, code: str) -> str:
    # Each language's own screenshots and clips (the game in that language, #4): the two
    # galleries come from press_media.html, whose English is the translator's source.
    media = PRESS_MEDIA.read_text(encoding="utf-8").replace("\r\n", "\n").replace("@CODE@", code)
    shots, clips = media.split("    </div>\n", 1)
    shots += "    </div>"
    clips = clips.rstrip("\n")
    galleries = list(re.finditer(r'    <div class="gallery">\n.*?\n    </div>', src, re.S))
    assert len(galleries) >= 2, "press page: expected the screenshot and clip galleries"
    first, second = galleries[0], galleries[1]
    src = src[:first.start()] + shots + src[first.end():second.start()] + clips + src[second.end():]
    src = src.replace("1280 × 720 MP4", "616 × 346 MP4")
    src = src.replace('href="/DoodleWizards/press/doodle-wizards-presskit.zip"',
                      f'href="/DoodleWizards/press/{code}/doodle-wizards-presskit-{code}.zip"')
    src = re.sub(r"\(\.zip, \d+ MB\)", "(.zip, {size} MB)", src)
    src = src.replace("Logo, transparent PNG, 1280 × 672", "Logo, transparent PNG, {w} × {h}")
    if code in ZH_ART:
        src = src.replace('="/DoodleWizards/press/img/', f'="/DoodleWizards/press/{code}/img/')
        w, h = _png_size(DOCS / "DoodleWizards" / "press" / code / "img" / "doodle_wizards_logo_thumb.png")
        src = re.sub(r'(doodle_wizards_logo_thumb\.png" )width="\d+" height="\d+"', rf'\g<1>width="{w}" height="{h}"', src)
    return src


def frame(page: Page, code: str, src: str | None = None) -> str:
    """The English page with everything but its words made `code`'s: the page build.py
    fills with translations, and the one extract.py reads the English strings from."""
    if src is None:
        src = read(page.source)
    hl = HTML_LANG[code]
    own = page.url + code + "/"
    src = src.replace('<html lang="en">', f'<html lang="{hl}">', 1)
    src = src.replace(f'<link rel="canonical" href="{SITE}{page.url}">', f'<link rel="canonical" href="{SITE}{own}">')
    src = src.replace(f'<meta property="og:url" content="{SITE}{page.url}">', f'<meta property="og:url" content="{SITE}{own}">')
    if page.extra_font and code in EXTRA_FONT:
        src = src.replace("family=Patrick+Hand&display", f"family=Patrick+Hand&family={EXTRA_FONT[code]}&display", 1)

    nav = re.search(r'<nav class="langs"[^>]*>.*?</nav>', src, re.S)
    assert nav, (f"{page.url}: the English page has no <nav class=\"langs\"> language menu; copy the "
                 f"press kit's, with this page's paths, before it is translated")
    menu = nav.group(0).replace(' aria-current="page"', "")
    menu = menu.replace(f' hreflang="{hl}" lang="{hl}">', f' hreflang="{hl}" lang="{hl}" aria-current="page">')
    body_at = src.index("<body")
    before, after = src[body_at:nav.start()], src[nav.end():]
    localized = {p.url: p.url + code + "/" for p in PAGES}

    def link(m):
        attr, value = m.group(1), m.group(2)
        if value in localized:
            return f'{attr}="{localized[value]}"'
        if not re.match(r"(/|#|[a-z]+:)", value):
            return f'{attr}="{page.url}{value}"'      # a file beside the English page
        return m.group(0)

    fix = lambda part: re.sub(r'\b(href|src|poster)="([^"]*)"', link, part)
    src = src[:body_at] + fix(before) + menu + fix(after)
    if page.key == "press":
        src = _press(src, code)
    return src


# ---------------------------------------------------------------- files

def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def write(path: Path, text: str) -> None:
    """Writes with the line endings the file has now (a Windows checkout has CRLF), else LF."""
    crlf = path.exists() and b"\r\n" in path.read_bytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\r\n" if crlf else "\n") as f:
        f.write(text)


def context(page: Page, seg: Seg) -> str:
    return f"{page.key}/{seg.role}"


# ---------------------------------------------------------------- .po files (the subset lingo writes)

def po_escape(text: str) -> str:
    return (text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t"))


def po_unescape(text: str) -> str:
    return re.sub(r'\\(.)', lambda m: {"n": "\n", "t": "\t", "r": "\r"}.get(m.group(1), m.group(1)), text)


@dataclass
class Msg:
    msgctxt: str | None
    msgid: str
    msgstr: str = ""
    comments: list = field(default_factory=list)
    flags: list = field(default_factory=list)
    refs: list = field(default_factory=list)


def load_po(path: Path) -> list[Msg]:
    msgs = []
    for block in re.split(r"\n\s*\n", read(path).strip()):
        values, current, comments, flags = {}, None, [], []
        for line in block.split("\n"):
            if line.startswith("#."):
                comments.append(line[2:].strip())
            elif line.startswith("#,"):
                flags += [f.strip() for f in line[2:].split(",") if f.strip()]
            elif line.startswith("#"):
                continue
            elif (m := re.match(r'^(msgctxt|msgid|msgstr)\s+"(.*)"\s*$', line)):
                current = m.group(1)
                values[current] = po_unescape(m.group(2))
            elif (m := re.match(r'^"(.*)"\s*$', line)) and current:
                values[current] += po_unescape(m.group(1))
        if "msgid" not in values or (values["msgid"] == "" and "msgctxt" not in values):
            continue
        msgs.append(Msg(values.get("msgctxt"), values["msgid"], values.get("msgstr", ""), comments, flags))
    return msgs


def _quoted(keyword: str, text: str) -> str:
    if "\n" not in text[:-1]:
        return f'{keyword} "{po_escape(text)}"\n'
    pieces = text.split("\n")
    lines = [p + "\n" for p in pieces[:-1]] + ([pieces[-1]] if pieces[-1] else [])
    return f'{keyword} ""\n' + "".join(f'"{po_escape(line)}"\n' for line in lines)


def dump_po(header: list[str], msgs: list[Msg], preamble: str = "") -> str:
    out = [preamble, 'msgid ""\n', 'msgstr ""\n'] + [f'"{po_escape(h)}\\n"\n' for h in header]
    for msg in msgs:
        out.append("\n")
        out += [f"#. {c}\n" for c in msg.comments]
        out += [f"#: {r}\n" for r in msg.refs]
        if msg.flags:
            out.append(f"#, {', '.join(msg.flags)}\n")
        if msg.msgctxt is not None:
            out.append(_quoted("msgctxt", msg.msgctxt))
        out.append(_quoted("msgid", msg.msgid))
        out.append(_quoted("msgstr", msg.msgstr))
    return "".join(out)

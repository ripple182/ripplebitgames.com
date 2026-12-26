# ripplebitgames.com

This is the public static site for RippleBitGames and its game Doodle Wizards.
GitHub Pages serves `docs/` at https://ripplebitgames.com. It is plain HTML and CSS. The only build step is for translations: the translated pages are written by `tools/i18n/build.py` (see Translation).

## Public repo

- Everything in this repo is public, including history.
- Everything in `docs/` is on the live website.
- Only put files the website uses in `docs/`. Notes, drafts, plans and marketing docs live in the private `ripple182/SteamMarketing` repo, not here.
- Never commit secrets. No API keys, tokens, passwords, or private email addresses.
- Commit with `ripple182@users.noreply.github.com`.

## Layout

- `docs/index.html`: studio home.
- `docs/<lang>/index.html`: the studio home in the 14 other languages (`de`, `zh_CN`, ...), the same folder names as under `DoodleWizards/`.
- `docs/DoodleWizards/index.html`: game page.
- `docs/DoodleWizards/privacy/index.html`: the game's privacy policy, the URL the Google Play and App Store listings give. Every claim in it must match the game's code: re-check it when the game adds anything that sends or collects data.
- `docs/404.html`: lowercase redirect and not-found page. One file for every language: its script picks the text from the path, then from the browser's language.
- `docs/assets/`: `site.css` and images.
- `docs/CNAME` and `docs/.nojekyll`. Don't delete these.
- `tools/press_kit.py`: makes the press kit's screenshots, clips and zips, in every language, from the Steam store set (a folder outside this repo). Not served.
- `tools/i18n/`: the translation scripts (extract, build, check). Not served.
- `translations/`: `messages.pot` (written by `extract.py`) and one `<code>.po` per language (lingo's). `lingo.toml` at the root.

## Paths

- Paths are case-sensitive. The game page is `/DoodleWizards/`. The redirect in `404.html` covers lowercase.
- Use absolute `/assets/...` paths.

## Look

- Notebook-paper background, Patrick Hand font, colors from the CSS variables in `site.css`.
- Keep it light and fast. No JS frameworks or trackers.

## Social links on the game page

TikTok @doodlewizards, YouTube @DoodleWizards, Instagram doodlewizards, X @DoodleWizards1, Bluesky doodlewizards.bsky.social, r/DoodleWizards.
The Steam wishlist button links to app 5816900 with `utm_source=website` and `utm_content=game-page` or `press-kit`. Discord gets added later, if it exists.

## Before pushing

- Check the changed page at 375 px and at desktop width. Use a screenshot through a local server: `python -m http.server` from `docs/`.
- Confirm nothing in the diff is private.

## Hosting

- DNS lives in Cloudflare and must stay "DNS only" (grey cloud).
- The site's HTTPS certificate comes from GitHub, not Cloudflare.

## Rules

- Don't commit or push unless the user asks.

## Translation

Translated text goes through `lingo` (its MCP server, in `.mcp.json`, or `lingo <command> --game . --json`), following the shared `/lingo:translate` skill: its order, money rules and exit codes apply here. Never write a translation by hand or ask a model for one directly. A paid step (the `gemini` review) stops at a quote: show it and stop; only the user runs `lingo approve`.

The English pages are the source. The translated pages (`docs/<lang>/`, `docs/DoodleWizards/<lang>/`, `docs/DoodleWizards/press/<lang>/`, `docs/DoodleWizards/privacy/<lang>/`, 14 languages each) and the language table in `docs/404.html` are written by `tools/i18n/build.py` from the English page and `translations/<code>.po`. **Never edit a translated page by hand**: the next build overwrites it. Edit the English page, then:

1. `python tools/i18n/extract.py`: writes `translations/messages.pot` from the English pages (one entry per string; `msgctxt` is `<page>/<element>`).
2. `lingo sync`: merges every `.po` with it. A changed English string loses its old translation.
3. `lingo translate <codes>` (or all, with no codes): the new and changed strings, through the game's glossary (`lingo.toml`). `--dry-run` first shows what it would send.
4. `lingo check`: must exit 0. (`lingo review` only when the user asks: it is paid.)
5. `python tools/i18n/build.py`: writes the translated pages.
6. `python tools/i18n/check.py`: fails when any of the above is out of date (the template, a `.po`, lingo's checks, a built page, or a translation that lost a tag). Run it before pushing a change to an English page or a `.po`.

What the build changes besides the words, per language (`tools/i18n/pages.py` `frame`): `lang`, the canonical and `og:url` address, the language menu's current page, links to the site's own translated pages, the second font for Cyrillic and CJK (not on the studio home, as before), and on the press kit that language's own screenshots, clips, zip and (zh) logo. Every language has the same screenshots and clips under the same file names, so an alt text must be true for all of them. A string that is a name only (RippleBitGames, Godot, the social sites), an address or has no letters is not translated (`pages.NAMES`).

Inline tags with attributes are shown to lingo without them (`<a>`, or `<a1>`, `<a2>`): the build puts the addresses back. A translation whose tags or `{size}`, `{w}`, `{h}` differ from its English is refused and the English shown instead.

**The press kit's "About the game" is the Steam page's text.** Its translations are the store's own, put into the `.po` files as they are on Steam, not made by `lingo translate`. When the Steam text changes, copy it again in every language.

**A new page:** give the English page a language menu (`<nav class="langs">`) and the `hreflang` links like the others, add a `Page` to `PAGES` in `tools/i18n/pages.py`, then steps 1 to 6.

**A new language:** its code in `lingo.toml` and in `LANGS`, `HTML_LANG` and (Cyrillic, CJK) `EXTRA_FONT` of `tools/i18n/pages.py`; a menu line and a `hreflang` line on the four English pages; the folder's spellings in the two scripts of `docs/404.html`; its media with `tools/press_kit.py`. Then steps 1 to 6. Latin American Spanish is `es_MX`, as in the game, and is adapted from `es`.

The `.po` files were first filled from the pages already on the site by `tools/i18n/seed.py` (one-time, Thu Dec 17, 2026). The home page's `og:description` was a copy of its meta description in every language, so it is marked fuzzy: the build still shows it until `lingo translate` writes a real one.

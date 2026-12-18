# ripplebitgames.com

This is the public static site for RippleBitGames and its game Doodle Wizards.
GitHub Pages serves `docs/` at https://ripplebitgames.com. There is no build step. It is plain HTML and CSS.

## Public repo

- Everything in this repo is public, including history.
- Everything in `docs/` is on the live website.
- Only put files the website uses in `docs/`. Notes, drafts, plans and marketing docs live in the private `ripple182/SteamMarketing` repo, not here.
- Never commit secrets. No API keys, tokens, passwords, or private email addresses.
- Commit with `ripple182@users.noreply.github.com`.

## Layout

- `docs/index.html`: studio home.
- `docs/<lang>/index.html`: the studio home in the 12 other languages (`de`, `zh_CN`, ...), the same folder names as under `DoodleWizards/`.
- `docs/DoodleWizards/index.html`: game page.
- `docs/DoodleWizards/privacy/index.html`: the game's privacy policy, the URL the Google Play and App Store listings give. English only until lingo is set up here. Every claim in it must match the game's code: re-check it when the game adds anything that sends or collects data.
- `docs/404.html`: lowercase redirect and not-found page. One file for every language: its script picks the text from the path, then from the browser's language.
- `docs/assets/`: `site.css` and images.
- `docs/CNAME` and `docs/.nojekyll`. Don't delete these.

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

Translated text goes through `lingo` (its MCP server, in `.mcp.json`, or `lingo <command> --json`), following the shared `/lingo:translate` skill: its order, money rules and exit codes apply here. Never write a translation by hand or ask a model for one directly.
This repo has no `lingo.toml` yet. Until one exists, say so and stop rather than improvise; moving a project onto lingo is lingo's `docs/adopting.md`.
The translated text here is HTML, which lingo does not read: adopting lingo needs an extract step first (lingo reads only `.po` and plain-text folders). It lives in `docs/<lang>/`, `docs/DoodleWizards/<lang>/`, `docs/DoodleWizards/press/<lang>/` (12 languages each, plus English at the folder's root) and `docs/404.html` (every language in one file).

"""Fill the press kit's media from a Steam store set: screenshots, clips and the zips.

    python tools/press_kit.py <store set folder> [codes ...]
    python tools/press_kit.py --zips        # only the zips, from the media in docs/

The store set is one folder with screenshots/ (8 PNG, 1920 x 1080) and trailer/draw_it.mp4:
the English files, and one folder per language (de/, zh_CN/, ...) with the same names. It is
not in this repo. Per language this writes, under docs/DoodleWizards/press/[<code>/]:

    screenshots/<name>.jpg, <name>_thumb.jpg     the page's screenshots
    clips/<name>.mp4, <name>.jpg                 pieces of the trailer (CLIPS), 720p, no sound, and a still
    doodle-wizards-presskit[-<code>].zip         the same files with the logo and capsules

The English clips are 60 frames a second; the other languages' are 30, so 14 of each stay small.
The zips need the translations of the page's heading and labels, so run lingo translate first
(or run --zips again after it). Then set the zip's size on the English page (this prints it)
and run tools/i18n/build.py. Needs Pillow and ffmpeg."""

from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "i18n"))
import pages as P  # noqa: E402

PRESS = P.DOCS / "DoodleWizards" / "press"
# name: (from, to) in seconds of the trailer, and the still's second in the clip. Every
# language's trailer has the same cuts.
CLIPS = {"draw_its_mouth": (0.0, 6.4, 4.0), "draw_a_ride": (10.0, 16.0, 2.0),
         "sign_a_car": (16.0, 24.8, 4.2), "thousand_shots": (24.8, 29.6, 4.2)}
SCREENSHOTS = ["01_draw_a_spell", "02_draw_a_ride", "03_eraser_king", "04_your_name_is_a_car",
               "05_draw_its_mouth", "06_graphite_shard", "07_stolen_health_bar", "08_thousand_shots"]
ART = ["doodle_wizards_logo.png", "header_capsule_920x430.png", "main_capsule_1232x706.png"]


def folder(code: str) -> Path:
    return PRESS if code == "en" else PRESS / code


def ffmpeg(*args) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "4", *map(str, args)], check=True)


def media(store: Path, code: str) -> None:
    from PIL import Image
    shots, clips = folder(code) / "screenshots", folder(code) / "clips"
    for out, keep in ((shots, SCREENSHOTS), (clips, CLIPS)):
        out.mkdir(parents=True, exist_ok=True)
        for old in out.iterdir():
            if old.stem.removesuffix("_thumb") not in keep:
                old.unlink()
    source = store / "screenshots" / ("" if code == "en" else code)
    for name in SCREENSHOTS:
        image = Image.open(source / f"{name}.png").convert("RGB")
        assert image.size == (1920, 1080), (code, name, image.size)
        image.save(shots / f"{name}.jpg", quality=88, optimize=True, progressive=True)
        image.resize((640, 360), Image.LANCZOS).save(shots / f"{name}_thumb.jpg", quality=85, optimize=True)
    trailer = store / "trailer" / ("" if code == "en" else code) / "draw_it.mp4"
    for name, (start, end, still) in CLIPS.items():
        ffmpeg("-ss", start, "-t", round(end - start - 0.02, 2), "-i", trailer, "-an", "-vf", "scale=1280:720:flags=lanczos",
               *(["-crf", 25] if code == "en" else ["-r", 30, "-crf", 29]), "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-threads", 4,
               "-movflags", "+faststart", clips / f"{name}.mp4")
        ffmpeg("-ss", still, "-i", clips / f"{name}.mp4", "-frames:v", 1, "-q:v", 4, clips / f"{name}.jpg")


def readme(code: str) -> str:
    """The page's own words: its heading, what is there, its address."""
    po = P.TRANSLATIONS / f"{code}.po"
    said = {(m.msgctxt, m.msgid): m.msgstr for m in P.load_po(po)} if po.exists() else {}
    say = lambda ctxt, text: said.get((ctxt, text)) or text
    there = " · ".join([say("press/h2", "Fact sheet"), say("press/h2", "About the game"), say("press/h2", "Contact")])
    address = f"{P.SITE}/DoodleWizards/press/" + ("" if code == "en" else code + "/")
    return f'{say("press/h1", "Doodle Wizards press kit")} · RippleBitGames\n{there}\n{address}\n'


def make_zip(code: str) -> Path:
    name = "doodle-wizards-presskit" + ("" if code == "en" else f"-{code}")
    path = folder(code) / f"{name}.zip"
    files: list[tuple[str, bytes]] = []
    if code == "en":
        files += [(f"README{'' if c == 'en' else '_' + c}.txt", readme(c).encode("utf-8-sig")) for c in ["en", *P.LANGS]]
        files += [(f"art/{c}/{a}", (PRESS / c / "img" / a).read_bytes()) for c in sorted(P.ZH_ART) for a in ART]
    else:
        files.append(("README.txt", readme(code).encode("utf-8-sig")))
    art = PRESS / code / "img" if code in P.ZH_ART else PRESS / "img"
    files += [(f"art/{a}", (art / a).read_bytes()) for a in ART]
    files += [(f"screenshots/{s}.jpg", (folder(code) / "screenshots" / f"{s}.jpg").read_bytes()) for s in SCREENSHOTS]
    files += [(f"clips/{c}.mp4", (folder(code) / "clips" / f"{c}.mp4").read_bytes()) for c in CLIPS]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for inside, data in files:   # a fixed date: the same files make the same zip
            z.writestr(zipfile.ZipInfo(f"{name}/{inside}", (2026, 12, 26, 0, 0, 0)), data)
    return path


def main(argv: list[str]) -> int:
    zips_only = "--zips" in argv
    argv = [a for a in argv if a != "--zips"]
    if not zips_only and not argv:
        sys.exit(__doc__)
    codes = (argv if zips_only else argv[1:]) or ["en", *P.LANGS]
    for code in codes:
        if not zips_only:
            media(Path(argv[0]), code)
        path = make_zip(code)
        print(f"{code}: {path.relative_to(P.ROOT)}, {path.stat().st_size / 1e6:.1f} MB", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

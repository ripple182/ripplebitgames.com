"""Fail when the translations and the pages have drifted apart. Run before pushing.

    python tools/i18n/check.py

1. translations/messages.pot matches the English pages (else: extract.py).
2. every .po is merged with it (else: lingo sync).
3. lingo check passes (placeholders, length; fuzzy and untranslated strings are counted, not failed).
4. every translated page and the 404 page are what build.py writes from the .po files
   (else: build.py), and no translation lost a tag.

lingo is found as LINGO (the path of lingo.exe), else on PATH."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

import build
import extract
import pages as P


def lingo(*words: str) -> tuple[int, dict]:
    exe = os.environ.get("LINGO") or shutil.which("lingo")
    if not exe:
        sys.exit("lingo is not installed here: see docs/adopting.md in the lingo repo, step 1")
    done = subprocess.run([exe, *words, "--game", str(P.ROOT), "--json"], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", timeout=300)
    try:
        return done.returncode, json.loads(done.stdout)
    except json.JSONDecodeError:
        return done.returncode, {"stderr": done.stderr.strip()}


def main() -> int:
    failed = []
    if extract.main(["--check"]):
        failed.append("extract")
    code, data = lingo("sync", "--check")
    print(f"lingo sync --check: exit {code}")
    if code:
        failed.append("lingo sync (run: lingo sync)")
    code, data = lingo("check")
    print(f"lingo check: exit {code}, {data.get('failed', '?')} failed, {data.get('untranslated', '?')} untranslated")
    if code:
        for result in data.get("results", []):
            for row in result.get("failed", []):
                print(f"  {result['language']} {row.get('msgctxt')}: {row.get('why')}: {row.get('msgstr')}")
        failed.append("lingo check")
    if build.main(["--check"]):
        failed.append("build (run: python tools/i18n/build.py)")
    if failed:
        print("FAILED:", ", ".join(failed))
        return 1
    print("translations and pages agree")
    return 0


if __name__ == "__main__":
    sys.exit(main())

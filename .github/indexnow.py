"""Tell IndexNow (Bing and others) which pages changed in the last push.

Only pages listed in sitemap.xml are ever sent. If the last push can't be
compared, or the run was started by hand, every page in the sitemap is sent.
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

KEY = "1377f305418245b0a6f49180788da8b6"
SITE = "https://selfpwning.com"
ENDPOINT = os.environ.get("INDEXNOW_ENDPOINT", "https://api.indexnow.org/indexnow")
LIVE = os.environ.get("INDEXNOW_LIVE", SITE)  # changed only for local tests
WAIT_SECONDS = int(os.environ.get("INDEXNOW_WAIT", "900"))
POLL_SECONDS = 20


def sitemap_pages():
    """Map each file in the repo to its public address, from sitemap.xml."""
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    pages = {}
    for loc in ET.parse("sitemap.xml").iterfind("s:url/s:loc", ns):
        url = loc.text.strip()
        path = url.removeprefix(SITE + "/")
        pages[path + "index.html" if path == "" or path.endswith("/") else path] = url
    return pages


def changed_files():
    """Files changed by this push, or None if that can't be worked out."""
    before = os.environ.get("BEFORE", "")
    after = os.environ.get("AFTER", "")
    if not before or not after or not before.strip("0"):
        return None
    result = subprocess.run(
        ["git", "diff", "--name-only", before, after], capture_output=True, text=True
    )
    return set(result.stdout.split("\n")) if result.returncode == 0 else None


def live(path):
    request = urllib.request.Request(
        f"{LIVE}/{path}?indexnow={int(time.time())}",
        headers={"User-Agent": "selfpwning-indexnow"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read()
    except OSError:
        return None


def wait_until_live(files):
    """Wait for GitHub Pages to publish. Returns the files still not matching."""
    deadline = time.monotonic() + WAIT_SECONDS
    waiting = set(files)
    while True:
        for name in sorted(waiting):
            with open(name, "rb") as local:
                if live(name.removesuffix("index.html")) == local.read():
                    waiting.discard(name)
        if not waiting or time.monotonic() >= deadline:
            return waiting
        time.sleep(POLL_SECONDS)


def main():
    pages = sitemap_pages()
    changed = changed_files()
    key_file = f"{KEY}.txt"
    if changed is not None and key_file not in changed:
        pages = {name: url for name, url in pages.items() if name in changed}
    if not pages:
        print("No pages in the sitemap changed, so there is nothing to send.")
        return

    late = wait_until_live([key_file, *pages])
    if key_file in late:
        sys.exit(f"The key file isn't live at {LIVE}/{key_file}, so nothing was sent.")
    if late:
        print("::warning::Sending anyway, but not yet live:", ", ".join(sorted(late)))

    urls = sorted(pages.values())
    print("Sending:", *urls, sep="\n  ")
    body = {"host": SITE.removeprefix("https://"), "key": KEY, "urlList": urls}
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            print(f"IndexNow answered {response.status} (200 or 202 means received).")
    except urllib.error.HTTPError as error:
        sys.exit(f"IndexNow refused it: {error.code} {error.read().decode(errors='replace')}")


if __name__ == "__main__":
    main()

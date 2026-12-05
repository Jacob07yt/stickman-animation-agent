"""Find and download real photos from Wikimedia Commons, keeping only licences we can use on a monetised channel.

    python3 src/doc3d/photos.py search "Vincenzo Peruggia" [--limit 8]
    python3 src/doc3d/photos.py get "File:Vincenzo Peruggia.jpg" projects/<slug>/photos/peruggia.jpg

Accepted: public domain, CC0, CC BY, CC BY-SA (any version). Refused: non-commercial (NC), no-derivatives (ND),
fair use, unknown. Every download appends to <photos dir>/credits.json (title, author, licence, source URL) so the
video description can credit each image; CC BY / BY-SA images must be credited there.
"""
import json, re, sys, urllib.parse, urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "DocPhotoResearch/1.0 (educational documentary research; python-urllib)", "Accept-Encoding": "identity"}


def fetch(url, timeout=60, tries=6):
    """GET with polite retries: Wikimedia answers 429 when the shared network is busy; wait as it asks."""
    import time, urllib.error
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or k == tries - 1:
                raise
            time.sleep(min(60, int(e.headers.get("Retry-After") or 0) or 5 * 2 ** k))


def call(params):
    q = urllib.parse.urlencode(dict(params, format="json", formatversion=2))
    return json.loads(fetch(f"{API}?{q}"))


def strip(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def licence_ok(meta):
    lic = strip(meta.get("LicenseShortName", {}).get("value", "")) + " " + strip(meta.get("License", {}).get("value", ""))
    l = lic.lower()
    if re.search(r"\bnc\b|non-?commercial|\bnd\b|no-?deriv|fair use|copyrighted", l):
        return False, lic
    ok = bool(re.search(r"public domain|\bpd\b|pd-|cc0|cc[- ]by(-sa)?([- ][\d.]+)?", l))
    return ok, lic.strip()


def info(titles, width=1920):   # Wikimedia's standard thumbnail sizes only (see https://w.wiki/GHai)
    d = call({"action": "query", "titles": "|".join(titles), "prop": "imageinfo",
              "iiprop": "url|size|mime|extmetadata", "iiurlwidth": width})
    out = []
    for p in d["query"]["pages"]:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        ok, lic = licence_ok(meta)
        out.append({"title": p["title"], "ok": ok, "licence": lic, "width": ii.get("width"), "height": ii.get("height"),
                    "mime": ii.get("mime"), "url": ii.get("thumburl") or ii.get("url"), "page": ii.get("descriptionurl"),
                    "author": re.sub(r"^(.+?)\1+$", r"\1", strip(meta.get("Artist", {}).get("value", ""))) or "unknown",
                    "date": strip(meta.get("DateTimeOriginal", {}).get("value", "")),
                    "description": strip(meta.get("ImageDescription", {}).get("value", ""))[:200]})
    return out


def search(q, limit=8):
    d = call({"action": "query", "list": "search", "srsearch": f"{q} filetype:bitmap", "srnamespace": 6, "srlimit": limit})
    titles = [h["title"] for h in d["query"]["search"]]
    return info(titles) if titles else []


def get(title, dest):
    import time
    meta = info([title])[0]
    if meta["width"] and meta["width"] < 1920:          # ask for a standard thumbnail size, never the original
        meta = dict(meta, url=info([title], 1280 if meta["width"] >= 1280 else 960)[0]["url"])
    time.sleep(3)
    if not meta["ok"]:
        sys.exit(f"refused: {title} - licence {meta['licence']!r} is not usable")
    dest = Path(dest); dest.parent.mkdir(parents=True, exist_ok=True)
    # thumbnails are also served at the classic path on upload.wikimedia.org (the host allowed in this environment)
    url = re.sub(r"^https://thumb\.wikimedia\.org/wikipedia/", "https://upload.wikimedia.org/wikipedia/", meta["url"]).split("?")[0]
    dest.write_bytes(fetch(url, timeout=120))
    cf = dest.parent / "credits.json"
    credits = json.loads(cf.read_text()) if cf.exists() else []
    credits = [c for c in credits if c["file"] != dest.name] + [{"file": dest.name, **{k: meta[k] for k in ("title", "author", "licence", "page", "date")}}]
    cf.write_text(json.dumps(credits, indent=1, ensure_ascii=False))
    print(f"saved {dest} ({meta['licence']}, {meta['author']})")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "search":
        lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else 8
        for m in search(sys.argv[2], lim):
            print(f"{'OK ' if m['ok'] else 'NO '} {m['title']}  [{m['licence']}]  {m['width']}x{m['height']}  {m['date'][:20]}  {m['description'][:80]}")
    elif len(sys.argv) == 4 and sys.argv[1] == "get":
        get(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)

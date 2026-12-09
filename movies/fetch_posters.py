"""Optional: pre-build posters.json so the page doesn't look posters up in the browser.
Run from the movies/ folder:  python3 fetch_posters.py   (needs internet, no extra packages)
Re-running skips films already done, so you can stop and restart it.
To fix a wrong poster, edit its line in posters.json by hand (put "" to show no poster)."""
import json, re, time, urllib.parse, urllib.request, os, unicodedata, ssl, sys
try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    CTX = ssl.create_default_context()

UA = {"User-Agent": "ellacapellini.github.io film page (https://ellacapellini.github.io)"}

def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()

def wiki(q):
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(
        action="query", format="json", generator="search", gsrsearch=q, gsrlimit=5,
        prop="pageimages", piprop="thumbnail", pithumbsize=400, pilicense="any"))
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20, context=CTX) as r:
        pages = list(json.load(r).get("query", {}).get("pages", {}).values())
    pages.sort(key=lambda p: (not re.search(r"film|movie", p["title"], re.I), p.get("index", 99)))
    return pages

def find(f):
    want = [w for w in norm(re.sub(r"[:.].*$", "", f["title"])).split() if len(w) > 2]
    for q in (f"{f['title']} {f['year']} film", f"{f['title']} film"):
        for p in wiki(q):
            if "thumbnail" not in p: continue
            t = norm(p["title"])
            ok_words = not want or sum(w in t for w in want) / len(want) >= 0.6
            ok_year = not re.search(r"\(\d{4}", p["title"]) or str(f["year"]) in p["title"]
            if ok_words and ok_year: return p["thumbnail"]["source"]
    return ""

out = json.load(open("posters.json", encoding="utf-8")) if os.path.exists("posters.json") else {}
for f in json.load(open("movies.json", encoding="utf-8")):
    k = f"{f['title']} ({f['year']})"
    if k in out: continue
    try:
        url = find(f)
    except Exception as e:
        if "CERTIFICATE_VERIFY_FAILED" in str(e):
            sys.exit("\nSSL certificate problem on this Mac. Run:\n  /Applications/Python\\ 3.12/Install\\ Certificates.command\nthen run this script again.")
        print("skip (will retry next run):", k, "-", e); time.sleep(5); continue
    out[k] = url
    print(f["position"], k, "->", "ok" if url else "none")
    json.dump(out, open("posters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    time.sleep(0.5)
print("done:", sum(1 for v in out.values() if v), "posters,", sum(1 for v in out.values() if not v), "not found")

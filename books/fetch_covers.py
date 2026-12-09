"""Optional: pre-build covers.json so the page doesn't look covers up in the browser.
Run from the books/ folder:  python3 fetch_covers.py   (needs internet, no extra packages)
Re-running skips books already done, so you can stop and restart it."""
import json, re, time, urllib.error, urllib.parse, urllib.request, os, unicodedata, ssl, sys
try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    CTX = ssl.create_default_context()

PAUSE = {"gb": 0}   # Google Books asks for a break after too many requests

def get(url, **q):
    if "googleapis" in url and time.time() < PAUSE["gb"]:
        raise RuntimeError("429 (Google Books resting)")
    try:
        return _get(url, **q)
    except urllib.error.HTTPError as e:
        if e.code == 429 and "googleapis" in url:
            PAUSE["gb"] = time.time() + 90
        raise

def _get(url, **q):
    with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(q), timeout=20, context=CTX) as r:
        return json.load(r)

def norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return re.sub(r"[^a-z0-9 ]", " ", "".join(c for c in t if not unicodedata.combining(c)))

def gb(title, author):
    q = f'intitle:"{title}"' + (f' inauthor:"{author}"' if author else "")
    d = get("https://www.googleapis.com/books/v1/volumes", q=q, maxResults=6, printType="books")
    words = [w for w in norm(title).split() if len(w) > 3]
    for it in d.get("items", []):
        v = it.get("volumeInfo", {}); im = v.get("imageLinks", {})
        img = im.get("thumbnail") or im.get("smallThumbnail")
        if not img: continue
        got = norm(v.get("title", ""))
        if words and sum(w in got for w in words) < -(-len(words) * 6 // 10): continue
        return img.replace("http://", "https://").replace("&edge=curl", "")
    return ""

def ol(**q):
    d = get("https://openlibrary.org/search.json", limit=5, fields="cover_i", **q)
    for x in d.get("docs", []):
        if x.get("cover_i"): return f"https://covers.openlibrary.org/b/id/{x['cover_i']}-M.jpg"
    return ""

def find(t, a):
    errors = 0; limited = False
    for f in (lambda: gb(t, a), lambda: gb(t, ""), lambda: ol(title=t, author=a) if a else "", lambda: ol(title=t)):
        try:
            u = f()
            if u: return u
        except Exception as e:
            errors += 1
            if "429" in str(e): limited = True; continue
            if "CERTIFICATE_VERIFY_FAILED" in str(e):
                sys.exit("\nSSL certificate problem on this Mac. Run:\n  /Applications/Python\\ 3.12/Install\\ Certificates.command\nthen run this script again.")
            print("   lookup error:", e)
    if errors == 4 or limited: raise RuntimeError("rate limited or network problem, not saved")
    return ""

out = json.load(open("covers.json")) if os.path.exists("covers.json") else {}
for p in json.load(open("playlists.json", encoding="utf-8")):
    for b in p["books"]:
        k = f"{p['id']}|{b['title']}"
        if k in out: continue
        t = re.sub(r"\s*\(.*\)$", "", b["title"].split(" / ")[0])
        try: url = find(t, b["author"])
        except RuntimeError: print("skip (will retry next run):", t); continue
        out[k] = url
        print(p["id"], t, "->", "ok" if url else "none")
        json.dump(out, open("covers.json", "w", encoding="utf-8"), ensure_ascii=False)
        time.sleep(1)
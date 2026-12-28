"""Finds company job boards (Greenhouse / Lever / Ashby) and saves them to discovered.txt.
Sources: Hacker News 'Who is hiring' threads (startups) and the Common Crawl web index."""
import html, json, os, re, sys, time, urllib.parse, urllib.request

MAX_PAGES = int(os.environ.get("MAX_PAGES", 25))      # Common Crawl pages per pattern
PATTERNS = [
    ("greenhouse", r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_(?:board|app)\?for=)?([A-Za-z0-9_-]+)"),
    ("lever",      r"jobs\.lever\.co/([A-Za-z0-9_.-]+)"),
    ("ashby",      r"jobs\.ashbyhq\.com/([A-Za-z0-9_.%-]+)"),
]
CC_QUERY = {"greenhouse": ["boards.greenhouse.io/*", "job-boards.greenhouse.io/*"],
            "lever": ["jobs.lever.co/*"], "ashby": ["jobs.ashbyhq.com/*"]}
JUNK = {"embed", "jobs", "job", "careers", "career", "api", "v1", "static", "assets", "js", "css", "images", "img",
        "favicon.ico", "robots.txt", "sitemap.xml", "login", "signin", "apply", "search", "undefined", "null", "www"}

def fetch(url, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "my-job-finder"}), timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if i == tries - 1: raise
            time.sleep(3 * (i + 1))

def slugs_in(text):
    """Every (system, name) board mentioned in a piece of text."""
    found = set()
    for kind, pat in PATTERNS:
        for m in re.finditer(pat, html.unescape(text)):
            s = urllib.parse.unquote(m.group(1)).strip(".-_")
            if len(s) >= 2 and re.fullmatch(r"[A-Za-z0-9_.-]+", s) and s.lower() not in JUNK and not s.isdigit():
                found.add((kind, s))
    return found

def from_hn(threads=6):
    found = set()
    q = "https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=%d" % (threads * 2)
    ids = [h["objectID"] for h in json.loads(fetch(q))["hits"] if "hiring" in h.get("title", "").lower()][:threads]
    for i in ids:
        def walk(n):
            found.update(slugs_in(n.get("text") or ""))
            for c in n.get("children") or []: walk(c)
        walk(json.loads(fetch(f"https://hn.algolia.com/api/v1/items/{i}")))
    return found

def from_common_crawl():
    found = set()
    colls = [c["id"] for c in json.loads(fetch("https://index.commoncrawl.org/collinfo.json"))[:2]]
    for kind, queries in CC_QUERY.items():
        for coll in colls:
            for pattern in queries:
                base = f"https://index.commoncrawl.org/{coll}-index?url={urllib.parse.quote(pattern)}&output=json&fl=url"
                try:
                    pages = json.loads(fetch(base + "&showNumPages=true")).get("pages", 0)
                    for p in range(min(pages, MAX_PAGES)):
                        for line in fetch(f"{base}&page={p}").splitlines():
                            try: url = json.loads(line)["url"]
                            except Exception: continue
                            found.update(s for s in slugs_in(url) if s[0] == kind)
                except Exception as e:
                    print(f"  skipped {coll} {pattern}: {e}")
                print(f"  {kind}: {len(found)} boards so far")
    return found

def main():
    old = set()
    if os.path.exists("discovered.txt"):
        old = {tuple(l.strip().split(":", 1)) for l in open("discovered.txt") if ":" in l and not l.startswith("#")}
    found = set()
    for name, fn in (("Hacker News", from_hn), ("Common Crawl", from_common_crawl)):
        try:
            got = fn(); print(f"{name}: {len(got)} boards"); found |= got
        except Exception as e:
            print(f"{name} failed: {e}")
    allb = sorted(old | found)
    with open("discovered.txt", "w") as f:
        f.write("# Found automatically by discover.py. Do not edit; add your own to companies.txt\n")
        f.writelines(f"{k}:{s}\n" for k, s in allb)
    print(f"{len(allb)} boards saved ({len(found - old)} new)")

if __name__ == "__main__":
    main()

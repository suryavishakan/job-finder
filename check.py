"""Scans thousands of company job boards, saves new matching jobs, pushes them to your phone."""
import html, json, os, re, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

cfg = json.load(open("config.json"))
NOW = datetime.now(timezone.utc)
WORKERS = int(os.environ.get("WORKERS", 30))
DEAD_DAYS = 14   # a board that 404s is not retried for this long

def get(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "my-job-finder"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404 or attempt == 2: raise
            time.sleep(2 * (attempt + 1))     # 429 / 5xx: back off and retry
        except Exception:
            if attempt == 2: raise
            time.sleep(1)

def text(h):
    h = html.unescape(h or "")
    h = re.sub(r"<(br|/p|/li|/h\d|/div)[^>]*>", "\n", h)
    h = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", h)).strip()[:6000]

def annual(lo, hi, unit="year", cur="USD"):
    """Pay range as (low, high) US dollars per year, or None if unknown or not USD."""
    try:
        if (cur or "USD").upper() != "USD" or not lo: return None
        lo, hi, unit = float(lo), float(hi or lo), (unit or "year").lower()
        if "hour" in unit or hi < 500: lo, hi = lo * 2080, hi * 2080
        elif "month" in unit: lo, hi = lo * 12, hi * 12
        return (int(lo), int(hi)) if 20000 <= lo <= 2000000 and hi >= lo else None
    except (TypeError, ValueError):
        return None

_NUM = r"(\d{2,3}(?:,\d{3})+|\d{2,3}(?:\.\d+)?\s?[kK])"
SAL = re.compile(r"\$\s?" + _NUM + r"\s*(?:-|\u2013|\u2014|to)\s*\$?\s?" + _NUM)
def money(x):
    x = x.replace(",", "").replace(" ", "").lower()
    return float(x[:-1]) * 1000 if x.endswith("k") else float(x)
def parse_salary(t):
    m = SAL.search(t or "")
    return annual(money(m[1]), money(m[2])) if m else None

def iso_ms(ms):
    try: return datetime.fromtimestamp(int(ms) / 1000, timezone.utc).isoformat(timespec="seconds")
    except Exception: return None

def row(title, loc, url, company, desc=None, fetch=None, posted=None, sal=None):
    return dict(title=title, location=loc, url=url, company=company, _desc=desc, _fetch=fetch, posted=posted, _sal=sal)

def gh_detail(c, jid):
    d = get(f"https://boards-api.greenhouse.io/v1/boards/{c}/jobs/{jid}?pay_transparency=true")
    pay = [annual((r.get("min_cents") or 0) / 100, (r.get("max_cents") or 0) / 100, "year", r.get("currency_type"))
           for r in d.get("pay_input_ranges") or []]
    return dict(desc=text(d.get("content")), posted=d.get("first_published"), sal=next((p for p in pay if p), None))

def greenhouse(c):
    for j in get(f"https://boards-api.greenhouse.io/v1/boards/{c}/jobs")["jobs"]:
        jid = j["id"]
        yield row(j["title"], (j.get("location") or {}).get("name") or "", j["absolute_url"], c,
                  fetch=lambda c=c, jid=jid: gh_detail(c, jid))

def lever(c):
    for j in get(f"https://api.lever.co/v0/postings/{c}?mode=json"):
        cat = j.get("categories") or {}
        locs = cat.get("allLocations") or [cat.get("location") or ""]
        yield row(j["text"], " / ".join(locs), j.get("applyUrl") or j["hostedUrl"], c, desc=(j.get("descriptionPlain") or "")[:6000],
                  posted=iso_ms(j.get("createdAt")), sal=(lambda r: annual(r.get("min"), r.get("max"), r.get("interval"), r.get("currency")))(j.get("salaryRange") or {}))

def ashby(c):
    for j in get(f"https://api.ashbyhq.com/posting-api/job-board/{c}?includeCompensation=true")["jobs"]:
        if j.get("isListed") is False: continue
        locs = [j.get("location") or ""] + [x.get("location", "") for x in j.get("secondaryLocations") or []]
        if j.get("isRemote"): locs.append("Remote")
        yield row(j["title"], " / ".join(l for l in locs if l), j.get("applyUrl") or j["jobUrl"], c,
                  desc=j.get("descriptionPlain") or text(j.get("descriptionHtml")), posted=j.get("publishedAt"),
                  sal=next((a for a in (annual(x.get("minValue"), x.get("maxValue"), x.get("interval"), x.get("currencyCode"))
                            for x in (j.get("compensation") or {}).get("summaryComponents") or [] if x.get("compensationType") == "Salary") if a), None))

def days_old(t):
    try:
        d = datetime.fromtimestamp(t, timezone.utc) if isinstance(t, (int, float)) else datetime.fromisoformat(str(t).replace("Z", "+00:00"))
        return (NOW - (d if d.tzinfo else d.replace(tzinfo=timezone.utc))).days
    except Exception:
        return 0

def remoteok(_):
    for j in get("https://remoteok.com/api")[1:]:
        if days_old(j.get("date")) <= 3:
            yield row(j.get("position", ""), j.get("location") or "Remote", j["url"], j.get("company", ""), desc=text(j.get("description")),
                      posted=j.get("date"), sal=annual(j.get("salary_min"), j.get("salary_max")))

def remotive(_):
    for j in get("https://remotive.com/api/remote-jobs?category=software-dev&limit=300")["jobs"]:
        if days_old(j.get("publication_date")) <= 3:
            yield row(j["title"], j.get("candidate_required_location") or "Remote", j["url"], j.get("company_name", ""), desc=text(j.get("description")),
                      posted=j.get("publication_date"), sal=parse_salary(str(j.get("salary") or "")))

def arbeitnow(_):
    for j in get("https://www.arbeitnow.com/api/job-board-api")["data"]:
        if days_old(j.get("created_at")) <= 3:
            yield row(j["title"], j.get("location") or "", j["url"], j.get("company_name", ""), desc=text(j.get("description")),
                      posted=iso_ms(int(j["created_at"]) * 1000) if isinstance(j.get("created_at"), (int, float)) else None)

SOURCES = dict(greenhouse=greenhouse, lever=lever, ashby=ashby, remoteok=remoteok, remotive=remotive, arbeitnow=arbeitnow)

def has(words, t):
    return any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", t.lower()) for w in words)

def location_ok(loc):
    if not loc.strip(): return True
    for part in re.split(r"\s*(?:/|;|\||\bor\b)\s*", loc, flags=re.I):
        if has(cfg["locations"], part) and not has(cfg["exclude_locations"], part): return True
    return False

def matches(title, loc):
    return has(cfg["titles"], title) and not has(cfg["exclude"], title) and location_ok(loc)

def scan(task):
    kind, c = task
    src = f"{kind}:{c}"
    try:
        out = []
        for r in SOURCES[kind](c):
            if matches(r["title"], r["location"]):
                r["title"] = html.unescape(r["title"]).strip()
                out.append(r)
        return src, out
    except urllib.error.HTTPError as e:
        if e.code == 404: return src, "dead"
        print(f"  problem {src}: HTTP {e.code}")
    except Exception as e:
        print(f"  problem {src}: {e}")
    return src, None

def push(title, body, url=None):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic: return True   # ntfy is optional
    msg = {"topic": topic, "title": title, "message": body, "priority": 4}
    if url:
        msg["click"] = url
        msg["actions"] = [{"action": "view", "label": "Apply now", "url": url}]
    try:
        urllib.request.urlopen(urllib.request.Request("https://ntfy.sh", json.dumps(msg).encode()), timeout=15)
        return True
    except Exception as e:
        print("  push failed:", e); return False

def write_alert(new, test=False):
    """alert.md: first line = title, rest = body. The workflow posts it as a GitHub comment that notifies you."""
    if not new and not test: return
    def line(j):
        sal = f" · ${j['salary_min']//1000}k-${j['salary_max']//1000}k" if j.get("salary_min") else ""
        return f"- **{j['company']}** [{j['title']}]({j['url']}) · {j['location'] or 'location not listed'}{sal}"
    title = "Job finder test: alerts are working" if test else f"{len(new)} new job{'s' if len(new) != 1 else ''}: " + ", ".join(dict.fromkeys(j['company'] for j in new))[:80]
    body = "You'll get messages like this when new jobs show up." if test else "\n".join(line(j) for j in new[:40]) + (f"\n\n...and {len(new) - 40} more on your job page." if len(new) > 40 else "")
    open("alert.md", "w").write(title + "\n" + body + "\n")

def load(path, default):
    return json.load(open(path)) if os.path.exists(path) else default

def read_tasks():
    tasks = []
    for f in ("companies.txt", "discovered.txt"):
        if os.path.exists(f):
            tasks += [tuple(l.strip().split(":", 1)) for l in open(f) if ":" in l and not l.lstrip().startswith("#")]
    tasks = [t for t in dict.fromkeys(tasks) if t[0] in SOURCES and t[1].strip()]
    return tasks + [(b, "") for b in cfg["job_boards"]]

def main():
    state = load("seen.json", {})
    seen, known, dead = state.get("urls", {}), set(state.get("sources", [])), state.get("dead", {})
    jobs, descs = load("jobs.json", []), load("descs.json", {})
    today = NOW.date().isoformat()
    revive = (NOW - timedelta(days=DEAD_DAYS)).date().isoformat()

    all_tasks = read_tasks()
    tasks = [t for t in all_tasks if dead.get(f"{t[0]}:{t[1]}", "") <= revive]
    with ThreadPoolExecutor(WORKERS) as ex:
        results = list(ex.map(scan, tasks))
    ok = [r for r in results if isinstance(r[1], list)]
    if not ok: sys.exit("Every source failed - check your connection.")
    newly_dead = [r[0] for r in results if r[1] == "dead"]
    for s in newly_dead: dead[s] = today

    new = []
    for src, found in ok:
        for j in found:
            if j["url"] not in seen and src in known:   # a source's first scan is silent
                new.append(j | {"found": NOW.isoformat(timespec="seconds")})
            seen[j["url"]] = today
        known.add(src)

    def fill(j):   # fetch the full description, posted date and pay for new jobs only
        d, extra = j.get("_desc") or "", {}
        if j.get("_fetch"):
            try: extra = j["_fetch"]() or {}
            except Exception: extra = {}
            d = d or extra.get("desc", "")
        sal = j.get("_sal") or extra.get("sal") or parse_salary(d)
        return j, d, extra.get("posted") or j.get("posted"), sal
    with ThreadPoolExecutor(WORKERS) as ex:
        for j, d, posted, sal in list(ex.map(fill, new)):
            descs[j["url"]] = d
            j["posted"] = posted
            j["salary_min"], j["salary_max"] = sal if sal else (None, None)
    for j in new:
        for k in ("_desc", "_fetch", "_sal"): j.pop(k, None)

    write_alert(new)
    for j in new[:10]:
        push(f'{j["company"].title() if j["company"].islower() else j["company"]}: {j["title"]}', j["location"] or "Location not listed", j["url"])
    if len(new) > 10:
        push(f"+{len(new) - 10} more new jobs", "Open your job page to see them all")

    cutoff = (NOW - timedelta(days=3)).isoformat()
    jobs = new + [j for j in jobs if j["found"] > cutoff]
    descs = {j["url"]: descs[j["url"]] for j in jobs if descs.get(j["url"])}
    old = (NOW - timedelta(days=60)).date().isoformat()
    state = {"sources": sorted(known), "dead": {s: d for s, d in dead.items() if d > revive or s in newly_dead},
             "urls": {u: d for u, d in sorted(seen.items()) if d > old}}
    json.dump(jobs, open("jobs.json", "w"), indent=1)
    json.dump(descs, open("descs.json", "w"))
    json.dump(state, open("seen.json", "w"))
    json.dump(dict(checked=NOW.isoformat(timespec="seconds"), boards=len(ok), total=len(all_tasks), new=len(new)), open("status.json", "w"))
    print(f"{len(ok)}/{len(tasks)} boards checked ({len(all_tasks)} known, {len(newly_dead)} newly dead), {len(new)} new jobs")

if __name__ == "__main__":
    if "--test-push" in sys.argv:
        write_alert([], test=True)
        sys.exit(0 if push("Job finder is working", "You'll get new jobs like this.") else 1)
    main()

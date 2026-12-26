"""Collects open jobs that people in Bangladesh can apply for and writes jobs.json.

Only two kinds of sources are used: public job APIs that allow reuse with a link back,
and the public job boards that companies publish for their own openings.
"""
import csv, datetime as dt, html, json, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
DHAKA = dt.timezone(dt.timedelta(hours=6))
AGENT = "AajKaaj/1.0 (+https://github.com/shanto070/aaj-kaaj)"
KEEP_DAYS = 14           # a dated job stays on the page this long
SEEN_DAYS = 120          # an id is forgotten this long after it was last online
BANGLADESH = re.compile(r"bangladesh|dhaka|chattogram|chittagong|sylhet|khulna|rajshahi|gazipur|cox.?s bazar", re.I)

CATEGORIES = [           # the first match wins
    ("qa", r"\bs?qa\b|quality assurance|\btest(er|ing)?\b|\bsdet\b"),
    ("product", r"product (manager|owner|analyst|lead)|scrum|\bproject|program(me)? manager|delivery lead|production manager"),
    ("it", r"dev(sec)?ops|\bsre\b|site reliability|\bcloud\b|network|infrastructure|security|sys(tem)?s? admin|\bit\b|\bict\b|"
           r"kubernetes|openshift|ansible|linux|platform engineer"),
    ("data", r"\bdata\b|analytics|business intelligence|\bbi\b|statistic|(business|reporting|research) analyst"),
    ("marketing", r"lead generation|outreach|link building|media buying|\bads\b|content|writ(er|ing)|landing page|social media"),
    ("design", r"design|\bu[ix]\b|animat|visuali[sz]er|video|motion|illustrat|photo|artist|multimedia|creative"),
    ("software", r"software|developer|full.?stack|front.?end|back.?end|programmer|\bweb\b|\bandroid\b|\bios\b|flutter|python|\bphp\b|\bjava\b|"
                 r"\.net\b|react|node|\bai\b|machine learning|\bml\b|\bcto\b|chief technology|tech(nical)? lead|blockchain|middleware|"
                 r"engineering manager|solutions? architect|automation engineer|moodle"),
    ("finance", r"account(ant|ing|s\b)|financ|audit|\bbank|credit|\btax\b|payroll|bookkeep|actuar|internal control"),
    ("marketing", r"market|sales|business development|\bseo\b|brand|growth|partnership|account (executive|manager|director)|copywrit|"
                  r"communication|communit|alliances"),
    ("support", r"customer|support|call cent|contact cent|client|claims|help ?desk|voice|\bbpo\b"),
    ("office", r"\bhr\b|human resource|recruit|talent|admin|operation|office|coordinator|assistant|executive|tender|compliance"),
]
CATEGORIES = [(k, re.compile(p, re.I)) for k, p in CATEGORIES]
FRESHER = re.compile(r"\bintern(ship)?\b|trainee|\bjunior\b|\bjr\b|fresher|graduate|entry.level|apprentice", re.I)
ELSEWHERE = re.compile(r"(remote|based|only|from|within)[^,]{0,12}\b(eu|emea|europe|us|usa|uk|canada|latam|india|brazil|germany)\b|\b(us|uk|eu)\b.{0,3}(only|based)", re.I)
NOT_FRESHER = re.compile(r"\bsenior\b|\bsr\b|\blead\b|manager|head of|director|principal|\bstaff\b|chief", re.I)


def category(title):
    return next((k for k, p in CATEGORIES if p.search(title)), "other")


def is_fresher(title, level=""):
    return bool(FRESHER.search(f"{title} {level}")) and not NOT_FRESHER.search(title)


def clean(text):
    return re.sub(r"\s+", " ", html.unescape(str(text or ""))).strip()


def day(value):
    """Epoch seconds, epoch milliseconds or an ISO time as a date in Dhaka, or None."""
    if not value:
        return None
    try:
        if isinstance(value, (int, float)) or str(value).isdigit():
            n = float(value)
            t = dt.datetime.fromtimestamp(n / 1000 if n > 1e11 else n, dt.timezone.utc)
        else:
            t = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            t = t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None
    return t.astimezone(DHAKA).date().isoformat()


def salary(low, high, currency, period):
    if not (low or high):
        return ""
    amount = " to ".join(f"{int(float(x)):,}" for x in dict.fromkeys(x for x in (low, high) if x))
    period = {"annual": "a year", "yearly": "a year", "year": "a year", "monthly": "a month", "month": "a month",
              "weekly": "a week", "hourly": "an hour", "hour": "an hour", "daily": "a day"}.get(str(period or "").lower(), "")
    return clean(f"{currency or ''} {amount} {period}")


def job(uid, title, company, place, url, source, posted=None, level="", kind="", pay="", remote=False):
    title = clean(title)
    return {"id": uid, "title": title, "company": clean(company), "place": clean(place), "url": url, "source": source,
            "posted": posted, "kind": clean(kind), "pay": pay, "remote": bool(remote),
            "cat": category(title), "fresher": is_fresher(title, level)}


def fetch(url, tries=3):
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if n == tries - 1 or e.code not in (429, 500, 502, 503, 504):
                raise
            wait = e.headers.get("Retry-After") or ""
            time.sleep(min(int(wait), 90) if wait.isdigit() else 5 * (n + 1))
        except (urllib.error.URLError, TimeoutError, ValueError):
            if n == tries - 1:
                raise
            time.sleep(5 * (n + 1))


def names(value):
    return [clean(v.get("name") if isinstance(v, dict) else v) for v in value or []]


# Feeds of remote jobs --------------------------------------------------------------------------------------

def himalayas(today, get=fetch):
    """Remote jobs that accept people in Bangladesh, including jobs open to the whole world."""
    oldest, out = (today - dt.timedelta(days=KEEP_DAYS)).isoformat(), []
    for page in range(1, 41):
        q = urllib.parse.urlencode({"country": "BD", "ai_training": "hide", "sort": "recent", "page": page})
        rows = get(f"https://himalayas.app/jobs/api/search?{q}").get("jobs") or []
        fresh = [r for r in rows if (day(r.get("pubDate")) or "") >= oldest]
        for r in fresh:
            if r.get("expiryDate") and (day(r["expiryDate"]) or "9") < today.isoformat():
                continue
            level = r.get("seniority") or []
            where = names(r.get("locationRestrictions"))
            if not where and ELSEWHERE.search(r["title"]):      # called worldwide, but the title names another region
                continue
            out.append(job("him:" + r["guid"], r["title"], r["companyName"], "Bangladesh" if where == ["Bangladesh"] else "" if where else "Worldwide", r["applicationLink"],
                           "Himalayas", day(r["pubDate"]), " ".join(level if isinstance(level, list) else [level]), r.get("employmentType"),
                           salary(r.get("minSalary"), r.get("maxSalary"), r.get("currency"), r.get("salaryPeriod")), True))
        if not fresh or not rows:
            break
        time.sleep(0 if get is not fetch else 1.5)
    return out


def jobicy(today, get=fetch):
    """Remote jobs that are open to people anywhere."""
    out = []
    for r in get("https://jobicy.com/api/jobs?geo=anywhere&count=200").get("jobs") or []:
        where = clean(r.get("jobGeo"))
        if where.lower() in ("anywhere", "worldwide") or BANGLADESH.search(where):
            kind = r.get("jobType")
            out.append(job(f"jcy:{r['id']}", r["jobTitle"], r["companyName"], "Worldwide", r["url"], "Jobicy", day(r.get("pubDate")), r.get("jobLevel") or "",
                           ", ".join(kind) if isinstance(kind, list) else kind,
                           salary(r.get("salaryMin"), r.get("salaryMax"), r.get("salaryCurrency"), r.get("salaryPeriod")), True))
    return out


# Boards that companies run for their own openings ----------------------------------------------------------

def lever(b, get):
    for r in get(f"https://api.lever.co/v0/postings/{b['slug']}?mode=json"):
        c = r.get("categories") or {}
        yield r["id"], r["text"], " ".join([c.get("location") or ""] + (c.get("allLocations") or [])), c.get("location"), r["hostedUrl"], \
            r.get("createdAt"), c.get("commitment"), r.get("workplaceType") == "remote"


def greenhouse(b, get):
    for r in get(f"https://boards-api.greenhouse.io/v1/boards/{b['slug']}/jobs")["jobs"]:
        where = (r.get("location") or {}).get("name")
        yield r["id"], r["title"], f"{where} {r['title']}", where, r["absolute_url"], r.get("first_published"), "", "remote" in str(where).lower()


def ashby(b, get):
    for r in get(f"https://api.ashbyhq.com/posting-api/job-board/{b['slug']}")["jobs"]:
        more = " ".join(str(x.get("location")) for x in r.get("secondaryLocations") or [])
        yield r["id"], r["title"], f"{r.get('location')} {more}", r.get("location"), r["jobUrl"], r.get("publishedAt"), \
            re.sub(r"(?<=[a-z])(?=[A-Z])", " ", r.get("employmentType") or ""), r.get("isRemote")


def workable(b, get):
    for r in get(f"https://apply.workable.com/api/v1/widget/accounts/{b['slug']}")["jobs"]:
        where = ", ".join(x for x in (r.get("city"), r.get("country")) if x)
        yield r["shortcode"], r["title"], where, where, r["url"], r.get("published_on"), r.get("employment_type"), r.get("telecommuting")


def manatal(b, get):
    url = f"https://www.careers-page.com/api/v1.0/c/{b['slug']}/jobs/"
    for _ in range(45):
        d = get(url)
        for r in d["results"]:
            where = r.get("location_display") or ", ".join(x for x in (r.get("city"), r.get("country")) if x)
            yield r["hash"], r["position_name"], where, where, f"https://www.careers-page.com/{b['slug']}/job/{r['hash']}", None, "", False
        url = d.get("next")
        if not url:
            return
        time.sleep(0 if get is not fetch else 0.7)


SYSTEMS = {"lever": lever, "greenhouse": greenhouse, "ashby": ashby, "workable": workable, "manatal": manatal}


def board(b, get=fetch):
    out = []
    for uid, title, search, place, url, posted, kind, remote in SYSTEMS[b["system"]](b, get):
        search = clean(search)
        if BANGLADESH.search(search) or (b.get("home") and not search):
            if re.match(r"join .* network$", clean(title), re.I):      # a mailing list, not a job
                continue
            out.append(job(f"{b['system'][:3]}:{b['slug']}:{uid}", title, b["company"], place, url, b["company"], day(posted), "", kind, "", remote))
    return out


# Everything together ---------------------------------------------------------------------------------------

def merge(found, seen, today):
    """Drops repeats and old posts, and notes the day on which each job first appeared here."""
    first_run, now, out, titles = not seen, today.isoformat(), [], set()
    oldest = (today - dt.timedelta(days=KEEP_DAYS)).isoformat()
    for j in found:
        old = seen.get(j["id"])
        j["first"] = old[0] if old else (j["posted"] or "") if first_run else now
        seen[j["id"]] = [j["first"], now]
        key = (j["title"].lower(), j["company"].lower())
        if key in titles or (j["remote"] and j["posted"] and j["posted"] < oldest):
            continue
        titles.add(key)
        out.append(j)
    limit = (today - dt.timedelta(days=SEEN_DAYS)).isoformat()
    for k in [k for k, v in seen.items() if v[1] < limit]:
        del seen[k]
    out.sort(key=lambda j: j["title"].lower())
    out.sort(key=lambda j: j["posted"] or j["first"] or "", reverse=True)
    return out


def main():
    today = dt.datetime.now(DHAKA).date()
    cfg = json.loads((HERE / "sources.json").read_text("utf-8"))
    seen_file, found, failed = HERE / "seen.json", [], []
    seen = json.loads(seen_file.read_text("utf-8")) if seen_file.exists() else {}
    work = [(f, lambda f=f: globals()[f](today)) for f in cfg["feeds"]] + [(b["slug"], lambda b=b: board(b)) for b in cfg["boards"]]
    for name, run in work:
        try:
            got = run()
            print(f"{name}: {len(got)}")
            found += got
        except Exception as e:                                          # one broken source must not stop the others
            print(f"{name}: failed, {type(e).__name__}: {e}")
            failed.append(name)
    jobs = merge(found, seen, today)
    print(len(jobs), "jobs,", len(failed), "sources failed")
    if len(jobs) < 20:
        sys.exit("Too few jobs, so yesterday's page stays online.")
    (HERE / "jobs.json").write_text(json.dumps({"day": today.isoformat(), "jobs": jobs}, ensure_ascii=False), "utf-8")
    seen_file.write_text(json.dumps(dict(sorted(seen.items())), indent=0) + "\n", "utf-8")

    log, old = HERE / "history.csv", []
    if log.exists():
        with log.open(encoding="utf-8", newline="") as f:
            old = [r for r in csv.DictReader(f) if r["day"] != today.isoformat()]
    keys = list(dict.fromkeys(k for k, _ in CATEGORIES)) + ["other"]
    row = {"day": today.isoformat(), "open": len(jobs), "new": sum(j["first"] == today.isoformat() for j in jobs),
           "fresher": sum(j["fresher"] for j in jobs), **{k: sum(j["cat"] == k for j in jobs) for k in keys}}
    with log.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(row), restval="", extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(old + [row])


if __name__ == "__main__":
    main()

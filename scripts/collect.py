#!/usr/bin/env python3
"""Daily collector for the open calls page. Standard library only.

Each source is independent: if one fails, its rows from the previous run are kept.
Writes data/auto.json.
"""
import datetime as dt
import email.utils
import gzip
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.error
import urllib.request
import uuid

UA = "Mozilla/5.0 (compatible; open-calls-tracker/1.0; +https://github.com/Khan-Mohammad-Habibullah/Job-and-Funding)"
TODAY = dt.date.today()
OUT = "data/auto.json"
CACHE = "data/grantsgov_cache.json"
FIRST = "data/first_seen.json"


def fetch(url, data=None, headers=None, timeout=60, tries=2):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(5 * 3 ** attempt)


ROBOTS, ROBOTS_DOWN = {}, set()


def allowed(url):
    """True when the site's robots.txt permits this address (wildcards included)."""
    u = urllib.parse.urlsplit(url)
    if u.netloc not in ROBOTS:
        try:
            text = fetch(f"{u.scheme}://{u.netloc}/robots.txt", tries=3, timeout=20)
        except urllib.error.HTTPError as e:
            text = "" if 400 <= e.code < 500 else None
        except Exception:
            text = None
        if text is None:
            ROBOTS_DOWN.add(u.netloc)
            text = "User-agent: *\nDisallow: /"
        groups, agents, in_rules = {}, [], False
        for line in text.splitlines():
            key, sep, value = line.split("#")[0].partition(":")
            key, value = key.strip().lower(), value.strip()
            if not sep:
                continue
            if key == "user-agent":
                if in_rules:
                    agents, in_rules = [], False
                agents.append(value.lower())
                groups.setdefault(value.lower(), [])
            elif key in ("allow", "disallow"):
                in_rules = True
                for a in agents:
                    if value:
                        groups[a].append((key == "allow", value))
        ROBOTS[u.netloc] = groups.get("open-calls-tracker", groups.get("*", []))
    path = (u.path or "/") + (f"?{u.query}" if u.query else "")
    best = (0, True)
    for ok, rule in ROBOTS[u.netloc]:
        pattern = re.escape(rule).replace(r"\*", ".*")
        if pattern.endswith(r"\$"):
            pattern = pattern[:-2] + "$"
        if re.match(pattern, path):
            best = max(best, (len(rule), ok))
    return best[1]


def get_page(url, **kw):
    if not allowed(url):
        down = urllib.parse.urlsplit(url).netloc in ROBOTS_DOWN
        raise RuntimeError("site did not answer when asked for its robots.txt" if down else "robots.txt does not allow this page")
    return fetch(url, **kw)


def clean(s, limit=None):
    s = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(s or "")))
    s = re.sub(r"\s+", " ", s).strip()
    if limit and len(s) > limit:
        s = s[:limit].rsplit(" ", 1)[0] + "…"
    return s


def iso(d):
    return d.isoformat() if d else ""


def parse_date(s):
    s = (s or "").strip()
    for fmt, pat in (("%Y-%m-%d", r"\d{4}-\d{2}-\d{2}"), ("%d.%m.%Y", r"\d{1,2}\.\d{1,2}\.\d{4}"),
                     ("%m/%d/%Y", r"\d{1,2}/\d{1,2}/\d{4}"), ("%d %B %Y", r"\d{1,2} [A-Z][a-z]+ \d{4}"),
                     ("%d %b %Y", r"\d{1,2} [A-Z][a-z]{2} \d{4}"), ("%d.%b.%Y", r"\d{1,2}\.[A-Z][a-z]{2}\.\d{4}")):
        m = re.search(pat, s)
        if m:
            try:
                return dt.datetime.strptime(m.group(0), fmt).date()
            except ValueError:
                pass
    return None


# ---------------------------------------------------------------- places
EUROPE = {
    "Albania", "Andorra", "Armenia", "Austria", "Belgium", "Bosnia and Herzegovina", "Bulgaria", "Croatia", "Cyprus",
    "Czechia", "Denmark", "Estonia", "Finland", "France", "Georgia", "Germany", "Greece", "Hungary", "Iceland",
    "Ireland", "Italy", "Kosovo", "Latvia", "Liechtenstein", "Lithuania", "Luxembourg", "Malta", "Moldova", "Monaco",
    "Montenegro", "Netherlands", "North Macedonia", "Norway", "Poland", "Portugal", "Romania", "Serbia", "Slovakia",
    "Slovenia", "Spain", "Sweden", "Switzerland", "Turkey", "Ukraine", "United Kingdom"}
OTHER = {
    "Argentina", "Australia", "Bangladesh", "Brazil", "Brunei", "Canada", "Chile", "China", "Colombia", "Egypt",
    "Ethiopia", "Ghana", "Hong Kong", "India", "Indonesia", "Iran", "Iraq", "Israel", "Japan", "Jordan", "Kazakhstan",
    "Kenya", "Kuwait", "Lebanon", "Macau", "Malaysia", "Mexico", "Morocco", "New Zealand", "Nigeria", "Oman",
    "Pakistan", "Peru", "Philippines", "Qatar", "Saudi Arabia", "Singapore", "South Africa", "South Korea",
    "Sri Lanka", "Taiwan", "Thailand", "Tunisia", "United Arab Emirates", "United States", "Uruguay", "Vietnam"}
CODES = dict(x.split(":") for x in (
    "AT:Austria AU:Australia BE:Belgium BR:Brazil CA:Canada CH:Switzerland CL:Chile CN:China CO:Colombia CY:Cyprus "
    "CZ:Czechia DE:Germany DK:Denmark EE:Estonia ES:Spain FI:Finland FR:France GB:United_Kingdom GR:Greece HK:Hong_Kong "
    "HU:Hungary IE:Ireland IL:Israel IN:India IS:Iceland IT:Italy JP:Japan KR:South_Korea KZ:Kazakhstan LB:Lebanon "
    "LU:Luxembourg MO:Macau MX:Mexico MY:Malaysia NL:Netherlands NO:Norway NZ:New_Zealand PL:Poland PT:Portugal "
    "QA:Qatar RO:Romania SA:Saudi_Arabia SE:Sweden SG:Singapore SI:Slovenia SK:Slovakia TH:Thailand TR:Turkey "
    "TW:Taiwan UA:Ukraine AE:United_Arab_Emirates UK:United_Kingdom US:United_States ZA:South_Africa EG:Egypt "
    "MA:Morocco AM:Armenia GE:Georgia PE:Peru AR:Argentina VN:Vietnam ID:Indonesia PK:Pakistan BD:Bangladesh").split())
CODES = {k: v.replace("_", " ") for k, v in CODES.items()}
US_STATES = ("Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Hawaii|Idaho|Illinois|"
             "Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|"
             "Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|"
             "North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|"
             "Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|District of Columbia")
ALIASES = {"USA": "United States", "U.S.": "United States", "UK": "United Kingdom", "England": "United Kingdom",
           "Scotland": "United Kingdom", "Wales": "United Kingdom", "Northern Ireland": "United Kingdom",
           "Czech Republic": "Czechia", "Korea": "South Korea", "Türkiye": "Turkey", "UAE": "United Arab Emirates",
           "The Netherlands": "Netherlands"}


def country_of(text):
    text = text or ""
    m = re.search(r"\(([A-Z]{2})\)\s*$", text.strip())
    if m and m.group(1) in CODES:
        return CODES[m.group(1)]
    names = {**{n: n for n in EUROPE | OTHER}, **ALIASES}
    found = [(text.rfind(k), v) for k, v in names.items() if re.search(rf"\b{re.escape(k)}(?!\w)", text)]
    if re.search(rf"\b({US_STATES})\b", text) and not found:
        return "United States"
    if re.search(r",\s*(A[LKZR]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\b", text) and not found:
        return "United States"
    return max(found)[1] if found else "Not stated"


# ---------------------------------------------------------------- job helpers
WANTED = re.compile(r"assistant[\s/-]+professor|tenure[\s-]*track|biträdande\s+(universitets)?lektor|"
                    r"associate senior lecturer|førsteamanuensis.*innsteg|junior professor|juniorprofess|"
                    r"faculty position", re.I)
UNWANTED = re.compile(r"post-?doc|\bphd\b|doctoral (student|candidate|position)|research assistant|"
                      r"teaching assistant|doktorand|intern\b|assistant to", re.I)
FIELDS = [
    ("Computer science & AI", r"comput|software|informat(ic|ion (system|tech|secur))|artificial intelligence|\bAI\b|machine learning|data scien|cyber|robot|datavetenskap|datalog"),
    ("Engineering", r"engineer|mechanic|electr|civil|aerospace|materials|manufactur|energy|teknik"),
    ("Mathematics & statistics", r"mathemat|statisti|matematik"),
    ("Physics & astronomy", r"physic|astro|quantum|photonic|fysik"),
    ("Chemistry", r"chemi|kemi"),
    ("Life sciences", r"biolog|biotech|genetic|genom|ecolog|neuro|zoolog|botan|microb|molecular"),
    ("Medicine & health", r"medic|health|clinic|nurs|pharm|surg|oncolog|psychiatr|dent|pediatr|radiolog|pathology|vård|hälso"),
    ("Earth & environment", r"environment|climate|geo|ocean|sustainab|agricult|forest|miljö"),
    ("Economics & business", r"econom|business|financ|account|management|marketing|ekonom"),
    ("Social sciences", r"sociolog|politic|psycholog|education|law\b|policy|anthropolog|communication|social|pedagog"),
    ("Arts & humanities", r"histor|philosoph|language|linguist|literature|art\b|arts|music|design|humanit|religio|architect"),
]


def field_of(*texts):
    for text in texts:
        for name, pat in FIELDS:
            if re.search(rf"\b(?:{pat})", text or "", re.I):
                return name
    return "Other / not stated"


def job(deadline, country, institution, title, detail, url, source, posted=None, context=""):
    blob = f"{title} {detail} {context}"
    if re.search(r"tenure[\s-]*track|biträdande", blob, re.I):
        kind = "Tenure track"
    elif re.search(r"fixed[\s-]term|temporary|visiting", blob, re.I):
        kind = "Fixed term"
    else:
        kind = "Not stated"
    note = "Collected automatically, not checked by hand."
    if posted:
        note += f" Posted {iso(posted)}."
    return {"deadline": iso(deadline) or "See advert", "country": country or "Not stated",
            "institution": re.sub(r"^Texas A$", "Texas A&M University", clean(institution, 120)) or "See advert", "title": clean(title, 200),
            "field": field_of(title, detail), "type": kind, "detail": clean(detail, 220) or "See advert.",
            "url": url, "source": source, "note": note}


def madgex(name, base):
    rows, seen = [], set()
    for kw in ("assistant professor", "tenure track"):
        stale = 0
        for page in range(1, 16):
            url = f"{base}?{urllib.parse.urlencode({'keywords': kw, 'page': page})}"
            items = re.findall(r"<item[ >].*?</item>", get_page(url), re.S)
            new = 0
            for it in items:
                tag = lambda t: (re.search(rf"<{t}[^>]*>(.*?)</{t}>", it, re.S) or [0, ""])[1]
                link = html.unescape(tag("link")).strip().split("?")[0]
                if not link or link in seen:
                    continue
                seen.add(link)
                new += 1
                head = clean(tag("title"))
                employer, _, title = head.partition(": ")
                if not title:
                    employer, title = "", head
                raw = html.unescape(tag("description"))
                lines = [x.strip() for x in raw.splitlines() if x.strip()]
                location = lines[-1] if lines else ""
                body = " ".join(lines[:-1])
                if employer and f"{employer}:" in body:
                    body = body.split(f"{employer}:", 1)[1]
                posted = email.utils.parsedate_to_datetime(tag("pubDate")).date() if tag("pubDate") else None
                if posted and (TODAY - posted).days > 90:
                    continue
                if UNWANTED.search(title) or not WANTED.search(f"{title} {body}"):
                    continue
                rows.append(job(None, country_of(location), employer, title, body, link, name, posted))
            time.sleep(1)
            stale = 0 if new else stale + 1
            if not items or stale == 2:
                break
    return rows


def euraxess():
    """The portal serves its ten newest adverts whatever the query, so matches are kept from day to day."""
    rows, seen = [], set()
    t = re.sub(r"\s+", " ", get_page("https://euraxess.ec.europa.eu/jobs/search"))
    blocks = re.split(r'(?=<ul class="ecl-content-block__primary-meta-container")', t)[1:]
    for b in blocks:
        m = re.search(r'<h3 class="ecl-content-block__title">\s*<a href="(/jobs/\d+)"[^>]*>(.*?)</a>', b, re.S)
        if not m or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        title = clean(m.group(2))
        if UNWANTED.search(title) or not WANTED.search(title):
            continue
        org = clean((re.search(r'primary-meta-item">(.*?)</li>', b, re.S) or [0, ""])[1])
        posted = parse_date((re.search(r"Posted on:\s*([^<]+)", b) or [0, ""])[1])
        text = clean(b)
        deadline = parse_date((re.search(r"Application Deadline:\s*(.{0,40})", text) or [0, ""])[1])
        if deadline and deadline < TODAY:
            continue
        loc = (re.search(r"Work Locations:\s*(.*?)(?:Research Field:|Researcher Profile:|$)", text) or [0, ""])[1]
        cm = re.search(r"Number of offers:\s*\d+,\s*([^,]+),", loc)
        desc = clean((re.search(r'content-block__description">(.*?)</div>', b, re.S) or [0, ""])[1])
        rows.append(job(deadline, country_of(cm.group(1) if cm else loc), org, title, desc,
                        "https://euraxess.ec.europa.eu" + m.group(1), "EURAXESS", posted))
    if not seen:
        raise RuntimeError("no listings found; page layout may have changed")
    try:
        earlier = [r for r in json.load(open(OUT))["jobs"] if r.get("feed") == "EURAXESS"]
    except (OSError, ValueError, KeyError):
        earlier = []
    have = {r["url"] for r in rows}
    cutoff = TODAY - dt.timedelta(days=90)
    rows += [r for r in earlier if r["url"] not in have and
             ((parse_date(r["deadline"]) or TODAY) >= TODAY) and (parse_date(r["deadline"]) or (parse_date(r["seen"]) or TODAY) >= cutoff)]
    return rows


COUNTRIES = "data/country_cache.json"
try:
    COUNTRY = json.load(open(COUNTRIES))
except (OSError, ValueError):
    COUNTRY = {}


def advert_country(path, loc, org):
    """The search list shows only a town; the country is on the advert page, which is read once."""
    if path not in COUNTRY:
        try:
            t = get_page("https://www.jobs.ac.uk" + path, tries=1)
            m = (re.search(r'"addressCountry"\s*:\s*"([^"]+)"', t) or
                 re.search(r"Location:\s*</th>\s*<td>(.*?)</td>", t, re.S))
            COUNTRY[path] = clean(m.group(1)) if m else ""
            time.sleep(1)
        except Exception:
            pass
    for text in (COUNTRY.get(path), loc, org):
        if country_of(text) != "Not stated":
            return country_of(text)
    return "Not stated"


def jobsacuk():
    rows, seen, total = [], set(), 0
    for kw in ("assistant professor", "tenure track"):
        q = urllib.parse.urlencode({"keywords": kw, "pageSize": 200, "sortOrder": 1})
        t = get_page(f"https://www.jobs.ac.uk/search/?{q}")
        for b in re.split(r'(?=<div class="j-search-result__result)', t)[1:]:
            m = re.search(r'<a href="(/job/[^"]+)">(.*?)</a>', b, re.S)
            if not m or m.group(1) in seen:
                continue
            seen.add(m.group(1))
            total += 1
            title = clean(m.group(2))
            if UNWANTED.search(title) or not WANTED.search(title):
                continue
            org = clean((re.search(r'j-search-result__employer">(.*?)</div>', b, re.S) or [0, ""])[1])
            dept = clean((re.search(r'j-search-result__department">(.*?)</div>', b, re.S) or [0, ""])[1])
            loc = clean((re.search(r"Location:(.*?)</div>", b, re.S) or [0, ""])[1])
            closes = re.search(r'date--blue[^"]*">\s*(\d{1,2} [A-Z][a-z]{2})', b)
            deadline = None
            if closes:
                deadline = dt.datetime.strptime(f"{closes.group(1)} {TODAY.year}", "%d %b %Y").date()
                if (TODAY - deadline).days > 30:
                    deadline = deadline.replace(year=TODAY.year + 1)
            if deadline and deadline < TODAY:
                continue
            rows.append(job(deadline, advert_country(m.group(1), loc, org), org, title,
                            f"{dept}. Location: {loc}", "https://www.jobs.ac.uk" + m.group(1), "jobs.ac.uk"))
        time.sleep(2)
    json.dump(COUNTRY, open(COUNTRIES, "w"), ensure_ascii=False, indent=0, sort_keys=True)
    if not total:
        raise RuntimeError("no listings found; page layout may have changed")
    return rows


VARBI = {"uu": "Uppsala University", "kth": "KTH", "lu": "Lund University", "su": "Stockholm University",
         "umu": "Umeå University", "ki": "Karolinska Institutet", "ltu": "Luleå University of Technology",
         "kau": "Karlstad University", "miun": "Mid Sweden University", "hh": "Halmstad University",
         "ju": "Jönköping University", "hkr": "Kristianstad University"}


def varbi():
    rows, failed = [], []
    for code, name in VARBI.items():
        try:
            feed = fetch(f"https://{code}.varbi.com/what:rssfeed/")
        except Exception:
            failed.append(code)
            continue
        for it in re.findall(r"<item>.*?</item>", feed, re.S):
            tag = lambda t: (re.search(rf"<{t}[^>]*>(.*?)</{t}>", it, re.S) or [0, ""])[1]
            title, link = clean(tag("title")), tag("link").strip()
            if UNWANTED.search(title) or not WANTED.search(title):
                continue
            deadline = None
            try:
                page = clean(fetch(link))
                m = re.search(r"(?:Last application date|Sista ansökningsdag|Application deadline|Last day of application)\s*:?\s*(.{0,40})", page, re.I)
                deadline = parse_date(m.group(1)) if m else None
                time.sleep(1)
            except Exception:
                pass
            if deadline and deadline < TODAY:
                continue
            posted = email.utils.parsedate_to_datetime(tag("pubDate")).date() if tag("pubDate") else None
            rows.append(job(deadline, "Sweden", name, title, clean(tag("description"), 220), link,
                            "University vacancy feed", posted))
        time.sleep(1)
    if len(failed) == len(VARBI):
        raise RuntimeError("all university feeds failed")
    return rows


def jobbnorge():
    rows, seen = [], set()
    for kw in ("assistant professor", "tenure track"):
        data = json.loads(fetch("https://publicapi.jobbnorge.no/v3/Jobs?" + urllib.parse.urlencode({"text": kw})))
        for j in data["jobs"]:
            title = clean(j.get("title"))
            if j["id"] in seen or UNWANTED.search(title) or not WANTED.search(f"{title} {j.get('summary')}"):
                continue
            seen.add(j["id"])
            deadline = parse_date(j.get("deadline"))
            if deadline and deadline < TODAY:
                continue
            rows.append(job(deadline, "Norway", j.get("employer"), title, j.get("summary"), j.get("link"),
                            "Jobbnorge", parse_date(j.get("publicationDate"))))
    return rows


def econjobmarket():
    rows = []
    for a in json.loads(fetch("https://backend.econjobmarket.org/data/zz_public/json/Ads")):
        kinds = str(a.get("position_types"))
        title = clean(a.get("adtitle"))
        if "Assistant Professor" not in kinds or UNWANTED.search(title):
            continue
        deadline = parse_date(a.get("deadline_date"))
        if deadline and deadline < TODAY:
            continue
        m = re.search(r"country_code['\"]?\s*:\s*['\"]([A-Z]{2})", str(a.get("locations")))
        r = job(deadline, CODES.get(m.group(1), m.group(1)) if m else "Not stated", a.get("name"), title,
                a.get("department"), a.get("url"), "EconJobMarket", parse_date(a.get("startdate")), a.get("adtext", "")[:3000])
        r["field"] = "Economics & business"
        rows.append(r)
    return rows


# ---------------------------------------------------------------- funding
EARLY = re.compile(r"early[\s-]career|early[\s-]stage|post[\s-]?doc|starting grant|junior researcher|newly qualified|fellowship|young|career[\s-]start", re.I)


def call(funder, title, deadline, kind, why, url, source, region, status="", opens=None, context=""):
    note = "Collected automatically, not checked by hand."
    if opens and opens > TODAY:
        note += f" Opens {iso(opens)}."
    if status:
        note += " " + status
    return {"funder": funder, "title": clean(title, 220), "deadline": iso(deadline) or "See call page",
            "type": kind, "fit": "High" if EARLY.search(f"{title} {context}") else "Not rated",
            "why": why, "url": url, "source": source, "region": region, "note": note}


EU_PROGRAMMES = ("HORIZON", "ERC", "EURATOM", "DIGITAL", "LIFE", "EU4H", "ERASMUS", "RFCS", "EDF")


def eu_portal():
    rows, seen, page, total = [], set(), 1, 1
    query = {"bool": {"must": [{"terms": {"type": ["1", "2", "8"]}}, {"terms": {"status": ["31094501", "31094502"]}}]}}
    while (page - 1) * 100 < total and page <= 30:
        b = uuid.uuid4().hex
        body = "".join(f'--{b}\r\nContent-Disposition: form-data; name="{n}"; filename="blob"\r\nContent-Type: application/json\r\n\r\n{json.dumps(v)}\r\n'
                       for n, v in (("query", query), ("languages", ["en"]), ("sort", {"field": "deadlineDate", "order": "DESC"})))
        d = json.loads(fetch(f"https://api.tech.ec.europa.eu/search-api/prod/rest/search?apiKey=SEDIA&text=***&pageSize=100&pageNumber={page}",
                             (body + f"--{b}--\r\n").encode(), {"Content-Type": f"multipart/form-data; boundary={b}"}, tries=4))
        total = d["totalResults"]
        for r in d["results"]:
            m = r.get("metadata", {})
            one = lambda k: (m.get(k) or [""])[0]
            ident = one("identifier") or one("callIdentifier")
            if not ident.upper().startswith(EU_PROGRAMMES) or ident in seen:
                continue
            dates = sorted(x for x in (parse_date(v) for v in m.get("deadlineDate", [])) if x and x >= TODAY)
            if not dates:
                continue
            seen.add(ident)
            url = one("url") or r.get("url")
            if not url or url.endswith(".json"):
                url = "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/topic-details/" + urllib.parse.quote(ident)
            kind = clean(one("typesOfAction")) or ("Cascade funding" if one("type") == "8" else "EU call")
            more = f" Later deadlines: {', '.join(iso(x) for x in dates[1:4])}." if len(dates) > 1 else ""
            rows.append(call(f"EU – {ident.split('-')[0]}", one("title") or r.get("summary"), dates[0], kind,
                             clean(f"{ident}. {one('callTitle')}", 200), url, "EU Funding & Tenders Portal", "eu",
                             more.strip(), parse_date(one("startDate")), kind))
        page += 1
        time.sleep(1)
    return rows


def vinnova():
    since = (TODAY - dt.timedelta(days=550)).isoformat()
    calls = {c["Diarienummer"]: c for c in json.loads(fetch(f"https://data.vinnova.se/api/utlysningar/{since}", timeout=180))}
    rounds = json.loads(fetch(f"https://data.vinnova.se/api/ansokningsomgangar/{since}", timeout=180))
    rows = []
    for x in rounds:
        deadline = parse_date(x.get("Stangningsdatum"))
        if x.get("Publik") != 1 or not deadline or deadline < TODAY or (deadline - TODAY).days > 730:
            continue
        parent = calls.get(x.get("DiarienummerUtlysning"), {})
        english = lambda d: d.get("TitelEngelska") if len(d.get("TitelEngelska") or "") > 3 else d.get("Titel")
        title = english(x) or english(parent)
        links = [l.get("URL") for l in (x.get("LankLista") or []) + (parent.get("LankLista") or []) if str(l.get("URL", "")).startswith("https://www.vinnova.se")]
        url = links[0] if links else "https://www.vinnova.se/sok-finansiering/hitta-finansiering/"
        desc = parent.get("BeskrivningEngelska") if len(parent.get("BeskrivningEngelska") or "") > 3 else parent.get("Beskrivning")
        rows.append(call("Vinnova", title, deadline, "Swedish innovation funding", clean(desc, 220) or "See call page.", url,
                         "Vinnova open data", "se", f"Diary no. {x.get('Diarienummer')}.", parse_date(x.get("Oppningsdatum"))))
    return rows


def sitevision(funder, url, host):
    """Forte embeds its call list as JSON in the page."""
    t = get_page(url)
    rows, seen = [], set()
    for m in re.finditer(r"registerInitialState\('[^']*',", t):
        try:
            state, _ = json.JSONDecoder().raw_decode(t[m.end():])
        except ValueError:
            continue
        stack = [state]
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack.extend(node)
                continue
            if not isinstance(node, dict):
                continue
            stack.extend(node.values())
            title, link = node.get("title"), node.get("url") or node.get("uri")
            ts = node.get("closeTs")
            deadline = dt.date.fromtimestamp(ts / 1000) if isinstance(ts, (int, float)) and ts > 0 else parse_date(str(node.get("closes") or node.get("closeDate") or ""))
            if not title or not link or not deadline or deadline < TODAY or link in seen:
                continue
            seen.add(link)
            opens = dt.date.fromtimestamp(node["openTs"] / 1000) if node.get("openTs") else None
            rows.append(call(funder, title, deadline, "Swedish research grant", clean(node.get("preamble"), 220) or "See call page.",
                             urllib.parse.urljoin(host, link), f"{funder} website", "se", "", opens, node.get("preamble") or ""))
    if not rows:
        raise RuntimeError("no call list found on page")
    return rows


def forte():
    return sitevision("Forte", "https://forte.se/en/funding/funding-opportunities", "https://forte.se")


def swedish(funder, title, deadline, opens, why, url, region="se", context="", status=""):
    return call(funder, title, deadline, "Nordic research grant" if funder.startswith("Nord") else "Swedish research grant",
                clean(why, 220) or "See call page.", url, f"{funder} website", region, status, opens, context)


def day(text, year=None):
    """'09 March 2027', or '03 February' with the year taken from elsewhere."""
    return parse_date(text) or (parse_date(f"{text.strip()} {year}") if year else None)


def vr():
    """The Swedish Research Council's feed lists its calls; the dates are on each call's page."""
    feed = get_page("https://www.vr.se/4.4f3e672a18df2c1c2d21dbef/12.4f3e672a18df2c1c2d21dbff.portlet?state=rss&sv.contenttype=text/xml;charset=UTF-8")
    rows, items = [], re.findall(r"<item>.*?</item>", feed, re.S)
    for it in items:
        tag = lambda t: clean((re.search(rf"<{t}>(.*?)</{t}>", it, re.S) or [0, ""])[1])
        if tag("status").lower().startswith("closed") or not tag("link"):
            continue
        t = get_page(tag("link"))
        time.sleep(1)
        span = clean((re.search(r'class="vignetteTag">(.*?)</p>', t, re.S) or [0, ""])[1])
        first, _, last = span.partition(" - ")
        closes = parse_date(last)
        opens = day(first, closes.year) if closes else None
        if opens and closes and opens > closes:
            opens = opens.replace(year=closes.year - 1)
        if closes and closes < TODAY:
            continue
        rows.append(swedish("Swedish Research Council (VR)", tag("title"), closes, opens, tag("description"), tag("link"),
                            context=tag("description"), status="" if closes else "Dates not yet published."))
    if not items:
        raise RuntimeError("the feed is empty")
    return rows


def formas():
    """Call pages are listed in the Formas sitemap; only those published in the last 14 months are read."""
    if not allowed("https://formas.se/sitemap1.xml.gz"):
        raise RuntimeError("site did not answer when asked for its robots.txt, or it does not allow this page")
    with urllib.request.urlopen(urllib.request.Request("https://formas.se/sitemap1.xml.gz", headers={"User-Agent": UA}), timeout=60) as r:
        raw = r.read()
    index = (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace")
    pages = [(parse_date(d), u) for u, d in re.findall(r"<loc>(https://formas\.se/en/[^<]*/calls/(20\d\d-\d\d-\d\d)-[^/<]+\.html)</loc>", index)]
    if not pages:
        raise RuntimeError("no call pages in the sitemap")
    rows = []
    for published, url in pages:
        if not published or (TODAY - published).days > 425:
            continue
        t = get_page(url)
        time.sleep(1)
        text = clean(re.sub(r"<(script|style)\b.*?</\1>", " ", t, flags=re.S))
        closes = parse_date((re.search(r"Last day of application:\s*(\d{4}-\d\d-\d\d)", text) or [0, ""])[1])
        if not closes or closes < TODAY:
            continue
        opens = parse_date((re.search(r"Open for applying:\s*(\d{4}-\d\d-\d\d)", text) or [0, ""])[1])
        title = clean((re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S) or [0, ""])[1])
        about = (re.search(r"WHAT CAN YOU APPLY FOR\?\s*(.*?)\s*WHO CAN APPLY", text, re.S | re.I) or [0, ""])[1]
        who = (re.search(r"WHO CAN APPLY\?\s*(.*?)\s*HOW MUCH", text, re.S | re.I) or [0, ""])[1]
        rows.append(swedish("Formas", title, closes, opens, about, url, context=who,
                            status="Dates are preliminary." if re.search(r"dates for the call for proposals are (tentative|preliminary)", text) else ""))
    return rows


def nordic(funder, listing):
    """NordForsk and Nordic Innovation use the same page layout: a 'Deadline dd.mm.yyyy' tag next to each title."""
    t, rows, found = get_page(listing), [], 0
    for m in re.finditer(r"Deadline\s+(\d{1,2}\.\d{1,2}\.\d{4})", t):
        found += 1
        closes = parse_date(m.group(1))
        near = t[max(0, m.start() - 900):m.end() + 900]
        links = [(abs(x.start() - min(900, m.start())), x) for x in re.finditer(r'<h4><a href="([^"]+)"[^>]*>(.*?)</a>', near, re.S)]
        if not links or not closes or closes < TODAY:
            continue
        x = min(links, key=lambda v: v[0])[1]
        teaser = re.search(r'<p class="(?:related|teaser)__te(?:aser|xt)">(.*?)</p>', t[m.end():m.end() + 2500], re.S)
        url = urllib.parse.urljoin(listing, x.group(1))
        if url not in {r["url"] for r in rows}:
            rows.append(swedish(funder, x.group(2), closes, None, teaser.group(1) if teaser else "", url))
    if not found:
        raise RuntimeError("no deadlines found; page layout may have changed")
    return rows


def stint():
    t = get_page("https://www.stint.se/en/")
    found = re.findall(r'<li><a href="([^"]+)"[^>]*>([^<]+)<(?:(?!</li>).)*?Last day to apply:\s*(\d{4}-\d\d-\d\d)', t, re.S)
    if "stint-scholarships-list" not in t:
        raise RuntimeError("call list not found; page layout may have changed")
    return [swedish("STINT", name, parse_date(d), None, "International cooperation in research and higher education.", url)
            for url, name, d in dict((x[0], x) for x in found).values() if parse_date(d) >= TODAY]


def ssf():
    t = get_page("https://strategiska.se/en/call-for-proposals/")
    items = re.findall(r'<a class="archive--link" href="([^"]+)">.*?<h2>(.*?)</h2>\s*(?:<p>(.*?)</p>)?.*?Last date for applications\s*([^<,]+)', t, re.S)
    if "archive--link" not in t:
        raise RuntimeError("call list not found; page layout may have changed")
    return [swedish("Swedish Foundation for Strategic Research (SSF)", name, parse_date(d), None, re.sub(r"^\s*he Found", "The Found", about), url)
            for url, name, about, d in items if parse_date(d) and parse_date(d) >= TODAY]


def wallenberg():
    t = get_page("https://kaw.wallenberg.org/en/funding-guide/calls")
    rows, found = [], 0
    for m in re.finditer(r'pretty-date__day">\s*(\d+)\s*</div>\s*<div class="pretty-date__month">\s*(\w+)\s*<span class="pretty-date__year">\s*(\d{4})', t):
        found += 1
        closes = parse_date(" ".join(m.groups()))
        link = re.search(r'href="(/en/calls/([^"]+))"', t[m.end():m.end() + 900])
        if not link or not closes or closes < TODAY:
            continue
        heads = re.findall(r"<h[2-4][^>]*>(.*?)</h[2-4]>", t[max(0, m.start() - 4000):m.start()], re.S)
        title = clean(heads[-1]) if heads else ""
        rows.append(swedish("Knut and Alice Wallenberg Foundation", title or link.group(2).replace("-", " ").capitalize(), closes, None, "",
                            "https://kaw.wallenberg.org" + link.group(1)))
    if not found:
        raise RuntimeError("no deadlines found; page layout may have changed")
    return rows


FOREIGN = re.compile(r"non-domestic \(non-U\.?S\.?\) entities \(foreign (organizations|institutions)\)|foreign (organizations|institutions)[^.;]{0,40}\b(are|is) eligible", re.I)
NOT_FOREIGN = re.compile(r"(foreign (organizations|institutions|entities)\)?[^.;]{0,60}\b(not eligible|not allowed|ineligible|may not apply))", re.I)


def grantsgov():
    """US federal grants whose notice says foreign organisations may apply."""
    try:
        cache = json.load(open(CACHE))
    except (OSError, ValueError):
        cache = {}
    hits, start, total = [], 0, 1
    while start < total:
        d = json.loads(fetch("https://api.grants.gov/v1/api/search2",
                             json.dumps({"rows": 200, "startRecordNum": start, "oppStatuses": "posted",
                                         "fundingCategories": "ST|HL|ED|ENV|EN|AG|ISS|HU|NR"}).encode(),
                             {"Content-Type": "application/json"}))["data"]
        total = d["hitCount"]
        hits += d["oppHits"]
        start += 200
    rows, checked = [], 0
    for h in hits:
        deadline = parse_date(h.get("closeDate"))
        if deadline and deadline < TODAY:
            continue
        key = str(h["id"])
        if key not in cache and checked < 900:
            try:
                s = json.loads(fetch("https://api.grants.gov/v1/api/fetchOpportunity", json.dumps({"opportunityId": int(key)}).encode(),
                                     {"Content-Type": "application/json"}))["data"].get("synopsis", {})
            except Exception:
                continue
            checked += 1
            text = clean(f"{s.get('applicantEligibilityDesc')} {s.get('synopsisDesc')}")
            cache[key] = {"foreign": bool(FOREIGN.search(text)) and not NOT_FOREIGN.search(text),
                          "summary": clean(s.get("synopsisDesc"), 200)}
            time.sleep(0.3)
        if cache.get(key, {}).get("foreign"):
            rows.append(call(f"US – {h.get('agency')}", h.get("title"), deadline, "US federal grant",
                             cache[key]["summary"] or "See notice.", f"https://www.grants.gov/search-results-detail/{key}",
                             "Grants.gov", "world", "The notice lists foreign organisations as eligible; confirm current rules."))
    json.dump(cache, open(CACHE, "w"), indent=0, sort_keys=True)
    return rows


def add_deadlines(rows):
    """Job-board feeds omit the closing date; read it once from each advert page."""
    path = "data/deadline_cache.json"
    try:
        cache = json.load(open(path))
    except (OSError, ValueError):
        cache = {}
    boards = ("Chronicle of Higher Education",)  # Science Careers refuses automated reading of advert pages
    checked, failures, keep = 0, {b: 0 for b in boards}, []
    for r in rows:
        if r["source"] in boards and r["deadline"] == "See advert":
            url = r["url"]
            if url not in cache and checked < 900 and failures[r["source"]] < 5:
                try:
                    t = get_page(url, timeout=30, tries=1)
                    m = re.search(r'"validThrough"\s*:\s*"(\d{4}-\d\d-\d\d)', t)
                    cache[url] = m.group(1) if m else ""
                    failures[r["source"]] = 0
                except Exception:
                    failures[r["source"]] += 1
                checked += 1
                time.sleep(0.7)
            if cache.get(url):
                if cache[url] < iso(TODAY):
                    continue
                r["deadline"] = cache[url]
                r["note"] += " Deadline is the advert's listed end date."
        keep.append(r)
    json.dump(cache, open(path, "w"), indent=0, sort_keys=True)
    print(f"advert pages read for deadlines: {checked}", flush=True)
    return keep


JOB_SOURCES = {
    "EURAXESS": euraxess,
    "jobs.ac.uk": jobsacuk,
    "Swedish university vacancy feeds": varbi,
    "Jobbnorge (Norway)": jobbnorge,
    "EconJobMarket": econjobmarket,
    "Science Careers": lambda: madgex("Science Careers", "https://jobs.sciencecareers.org/jobsrss/"),
    "Chronicle of Higher Education": lambda: madgex("Chronicle of Higher Education", "https://jobs.chronicle.com/jobsrss/"),
}
FUNDING_SOURCES = {
    "EU Funding & Tenders Portal": eu_portal,
    "Vinnova": vinnova,
    "Forte": forte,
    "Swedish Research Council": vr,
    "Formas": formas,
    "NordForsk": lambda: nordic("NordForsk", "https://www.nordforsk.org/calls"),
    "Nordic Innovation": lambda: nordic("Nordic Innovation", "https://www.nordicinnovation.org/funding-opportunities"),
    "STINT": stint,
    "Swedish Foundation for Strategic Research": ssf,
    "Knut and Alice Wallenberg Foundation": wallenberg,
    "Grants.gov (US)": grantsgov,
}


def main():
    os.makedirs("data", exist_ok=True)
    try:
        old = json.load(open(OUT))
    except (OSError, ValueError):
        old = {}
    try:
        first = json.load(open(FIRST))
    except (OSError, ValueError):
        first = {}
    result = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": [], "jobs": [], "funding": []}
    for kind, sources in (("jobs", JOB_SOURCES), ("funding", FUNDING_SOURCES)):
        before = {(r["feed"], r["url"], r["title"]): r["seen"] for r in old.get(kind, [])}
        for name, fn in sources.items():
            started = time.time()
            try:
                rows, ok, error = fn(), True, ""
                for r in rows:
                    r["feed"] = name
                    r["seen"] = min(before.get((name, r["url"], r["title"]), iso(TODAY)), first.get(r["url"], iso(TODAY)))
            except Exception as e:
                rows = [r for r in old.get(kind, []) if r["feed"] == name and (parse_date(r["deadline"]) or TODAY) >= TODAY]
                ok, error = False, f"{type(e).__name__}: {e}"[:200]
            result[kind] += rows
            result["sources"].append({"name": name, "kind": kind, "ok": ok, "count": len(rows), "error": error})
            print(f"{name}: {'ok' if ok else 'FAILED'} {len(rows)} rows {error} ({time.time() - started:.0f}s)", flush=True)
    # one row per advert, even when two portals carry it
    unique, jobs = set(), []
    for r in result["jobs"]:
        key = (re.sub(r"\W", "", r["title"].lower())[:80], re.sub(r"\W", "", r["institution"].lower())[:30])
        if r["url"] in unique or key in unique:
            continue
        unique.update([r["url"], key])
        jobs.append(r)
    order = lambda r: (parse_date(r["deadline"]) or dt.date.max, r["title"])
    result["jobs"] = sorted(add_deadlines(jobs), key=order)
    result["funding"] = sorted(result["funding"], key=order)
    result["europe"] = sorted(EUROPE)
    first.update({r["url"]: min(r["seen"], first.get(r["url"], r["seen"])) for k in ("jobs", "funding") for r in result[k]})
    oldest = iso(TODAY - dt.timedelta(days=400))
    json.dump({u: d for u, d in first.items() if d >= oldest}, open(FIRST, "w"), indent=0, sort_keys=True)
    with open(OUT, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=0)
    if not any(s["ok"] for s in result["sources"]):
        sys.exit("every source failed")


if __name__ == "__main__":
    main()

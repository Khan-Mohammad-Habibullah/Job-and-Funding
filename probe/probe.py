import json, urllib.request, urllib.parse, ssl, re, uuid
UA = "Mozilla/5.0 (compatible; open-calls-tracker/1.0; +https://github.com/Khan-Mohammad-Habibullah/Job-and-Funding)"
def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.headers.get("content-type"), r.read()

import datetime
out = {}
def txt(url, data=None, headers=None):
    return get(url, data, headers)[2].decode("utf-8","replace")
def run(name, fn):
    try: out[name] = fn()
    except Exception as e: out[name] = f"ERR {type(e).__name__}: {e}"[:300]
for host in ["euraxess.ec.europa.eu","www.jobs.ac.uk","www.academictransfer.com","www.timeshighereducation.com","www.nature.com","jobs.sciencecareers.org","jobs.chronicle.com","www.higheredjobs.com","formas.se","forte.se","www.vr.se","www.ukri.org"]:
    run("robots_"+host, lambda h=host: txt(f"https://{h}/robots.txt")[:2500])
def item(url, n=2):
    return re.findall(r"<item[ >].*?</item>", txt(url), re.S)[:n]
run("varbi", lambda: [re.sub(r"<description>.*?</description>", lambda m: m.group(0)[:200]+" ... "+m.group(0)[-700:], x, flags=re.S) for x in item("https://kth.varbi.com/what:rssfeed/")])
run("ukri", lambda: [x[:3000] for x in item("https://www.ukri.org/opportunity/feed/")])
def madgex():
    r = {}
    for p in [1,2]:
        t = txt(f"https://www.timeshighereducation.com/unijobs/jobsrss/?keywords=assistant+professor&page={p}")
        r[p] = re.findall(r"/listing/(\d+)/", t)[:8]
    r["full"] = item("https://www.nature.com/naturecareers/jobsrss/?keywords=assistant+professor")
    return r
run("madgex", madgex)
def html(url, pat, n=6000):
    t = txt(url); i = t.find(pat)
    return {"len": len(t), "at": i, "snip": re.sub(r"\s+"," ", t[max(i-300,0):i+n])}
run("euraxess", lambda: html("https://euraxess.ec.europa.eu/jobs/search?keywords=assistant%20professor", 'ecl-content-item'))
run("jobsacuk", lambda: html("https://www.jobs.ac.uk/search/?keywords=assistant+professor&pageSize=100", 'j-search-result__result', 3500))
run("highered_cats", lambda: sorted(set(re.findall(r"categoryFeed\.cfm\?catID=(\d+)[^>]*>([^<]*)<", txt("https://www.higheredjobs.com/rss/"))))[:200])
def ejm():
    d = json.loads(txt("https://backend.econjobmarket.org/data/zz_public/json/Ads"))
    return {"n": len(d), "keys": list(d[0].keys()), "ex": [{k:(str(v)[:150]) for k,v in x.items() if k!="adtext"} for x in d[:12]]}
run("ejm", ejm)
def eu():
    b = uuid.uuid4().hex
    def part(n, v): return f'--{b}\r\nContent-Disposition: form-data; name="{n}"; filename="blob"\r\nContent-Type: application/json\r\n\r\n{json.dumps(v)}\r\n'
    q = {"bool":{"must":[{"terms":{"type":["1","2","8"]}},{"terms":{"status":["31094501","31094502"]}}]}}
    body = (part("query", q) + part("languages", ["en"]) + part("sort", {"field":"deadlineDate","order":"DESC"}) + f"--{b}--\r\n").encode()
    d = json.loads(txt("https://api.tech.ec.europa.eu/search-api/prod/rest/search?apiKey=SEDIA&text=***&pageSize=100&pageNumber=2", body, {"Content-Type": f"multipart/form-data; boundary={b}"}))
    ex = []
    for r in d["results"][:6]:
        m = r["metadata"]
        ex.append({"ref": r.get("reference"), "url": r.get("url"), "summary": r.get("summary"), **{k: str(v)[:200] for k,v in m.items() if k in ("identifier","callIdentifier","callTitle","title","type","status","deadlineDate","startDate","frameworkProgramme","typesOfAction","deadlineModel","url","programmePeriod")}})
    return {"total": d["totalResults"], "keys": list(d["results"][0]["metadata"].keys()), "ex": ex}
run("eu", eu)
def gg():
    r = []
    for i in ["356893","356920"]:
        d = json.loads(txt("https://api.grants.gov/v1/api/fetchOpportunity", json.dumps({"opportunityId": int(i)}).encode(), {"Content-Type":"application/json"}))["data"]
        s = d.get("synopsis", {})
        r.append({"keys": list(s.keys()), "applicantTypes": s.get("applicantTypes"), "elig": str(s.get("applicantEligibilityDesc"))[:2500], "cats": s.get("fundingActivityCategories")})
    return r
run("gg", gg)
def vinnova():
    u = json.loads(txt("https://data.vinnova.se/api/utlysningar/2024-01-01"))
    a = json.loads(txt("https://data.vinnova.se/api/ansokningsomgangar/2024-01-01"))
    today = datetime.date.today().isoformat()
    op = [x for x in a if x.get("Publik")==1 and (x.get("Stangningsdatum") or "")[:10] >= today]
    ids = {x["Diarienummer"]: x for x in u}
    return {"open": len(op), "ex": [{"t": x["Titel"], "te": x["TitelEngelska"], "close": x["Stangningsdatum"], "open": x["Oppningsdatum"], "links": x["LankLista"][:2], "parent": {k: str(v)[:200] for k,v in ids.get(x["DiarienummerUtlysning"], {}).items() if k in ("Titel","TitelEngelska","BeskrivningEngelska","LankLista","Diarienummer")}} for x in op[:4]]}
run("vinnova", vinnova)
for n,u,p in [("formas","https://formas.se/en/start-page/apply-for-funding/all-calls.html","/calls/20"),("forte","https://forte.se/en/funding/funding-opportunities","/funding-opportunities/")]:
    run(n, lambda u=u,p=p: html(u,p,3000))
json.dump(out, open("probe/result.json","w"), indent=1, ensure_ascii=False)

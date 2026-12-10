import json, urllib.request, urllib.parse, ssl, re, uuid
UA = "Mozilla/5.0 (compatible; open-calls-tracker/1.0; +https://github.com/Khan-Mohammad-Habibullah/Job-and-Funding)"
def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.headers.get("content-type"), r.read()
G = {
 "ukri":"https://www.ukri.org/opportunity/feed/",
 "nih":"https://grants.nih.gov/grants/guide/newsfeed/fundingopps.xml",
 "nsf":"https://www.nsf.gov/rss/rss_www_funding_pgm_annc_inf.xml",
 "vinnova":"https://data.vinnova.se/api/utlysningar/2026-06-01",
 "vinnova2":"https://data.vinnova.se/api/ansokningsomgangar/2026-06-01",
 "formas":"https://formas.se/en/start-page/apply-for-funding/all-calls.html",
 "vr":"https://www.vr.se/english/applying-for-funding/calls.html",
 "forte":"https://forte.se/en/funding/funding-opportunities",
 "jobsacuk":"https://www.jobs.ac.uk/search/?keywords=assistant+professor&format=rss",
 "jobsacuk2":"https://www.jobs.ac.uk/jobs/computer-sciences/?format=rss",
 "jobsacuk3":"https://www.jobs.ac.uk/search/?keywords=assistant+professor&pageSize=100",
 "the":"https://www.timeshighereducation.com/unijobs/jobsrss/?keywords=assistant+professor",
 "nature":"https://www.nature.com/naturecareers/jobsrss/?keywords=assistant+professor",
 "jobrxiv":"https://jobrxiv.org/?feed=job_feed&search_keywords=assistant+professor&posts_per_page=100",
 "euraxess":"https://euraxess.ec.europa.eu/jobs/search?keywords=assistant%20professor",
 "highered":"https://www.higheredjobs.com/rss/categoryFeed.cfm?catID=68",
 "academictransfer":"https://www.academictransfer.com/en/jobs?q=assistant+professor",
 "academicpositions":"https://academicpositions.com/find-jobs?positions[0]=assistant-professor",
 "ajo":"https://academicjobsonline.org/ajo?joboutput=rss",
 "mathjobs":"https://www.mathjobs.org/jobs?joboutput=rss",
 "ejm":"https://backend.econjobmarket.org/data/zz_public/json/Ads",
 "cra":"https://cra.org/ads/feed/",
 "jobbnorge":"https://publicapi.jobbnorge.no/v3/Jobs?text=assistant%20professor",
 "jobbank":"https://jobbank.dk/job/rss?key=assistant%20professor",
 "philjobs":"https://philjobs.org/rss",
 "inomics":"https://inomics.com/rss",
 "universityaffairs":"https://universityaffairs.ca/search-job/feed/",
 "aps":"https://careers.aps.org/jobsrss/?keywords=assistant+professor",
 "science":"https://jobs.sciencecareers.org/jobsrss/?keywords=assistant+professor",
 "chronicle":"https://jobs.chronicle.com/jobsrss/?keywords=assistant+professor",
 "ethz":"https://jobs.ethz.ch/",
 "epfl":"https://www.epfl.ch/about/working/faculty-positions/",
}
for u in "uu kth lu su gu liu umu ki slu ltu oru kau lnu mdu miun mau bth hh his ju chalmers hkr du hb".split():
    G["varbi_"+u] = f"https://{u}.varbi.com/what:rssfeed/"
out = {}
def run(name, *a, **k):
    try:
        s, ct, body = get(*a, **k)
        t = body.decode("utf-8", "replace")
        out[name] = {"status": s, "type": ct, "bytes": len(body), "items": len(re.findall(r"<item[ >]|<entry[ >]", t)), "head": t[:2500]}
    except Exception as e:
        out[name] = {"error": f"{type(e).__name__}: {e}"[:200]}
for n, u in G.items(): run(n, u)
# EU Funding & Tenders portal search API (multipart POST)
b = uuid.uuid4().hex
def part(n, v): return f'--{b}\r\nContent-Disposition: form-data; name="{n}"; filename="blob"\r\nContent-Type: application/json\r\n\r\n{json.dumps(v)}\r\n'
q = {"bool":{"must":[{"terms":{"type":["1","2","8"]}},{"terms":{"status":["31094501","31094502"]}}]}}
body = (part("query", q) + part("languages", ["en"]) + part("sort", {"field":"deadlineDate","order":"ASC"}) + f"--{b}--\r\n").encode()
run("eu", "https://api.tech.ec.europa.eu/search-api/prod/rest/search?apiKey=SEDIA&text=***&pageSize=3&pageNumber=1", body, {"Content-Type": f"multipart/form-data; boundary={b}"})
run("grantsgov", "https://api.grants.gov/v1/api/search2", json.dumps({"rows":3,"oppStatuses":"posted"}).encode(), {"Content-Type":"application/json"})
json.dump(out, open("probe/result.json","w"), indent=1)

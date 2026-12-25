import importlib.util, time, urllib.request
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
for n in ("Swedish Research Council", "Formas", "NordForsk", "Nordic Innovation", "STINT", "Swedish Foundation for Strategic Research", "Knut and Alice Wallenberg Foundation", "Forte"):
    t0 = time.time()
    try: rows, e = c.FUNDING_SOURCES[n](), ""
    except Exception as x: rows, e = [], repr(x)
    print(f"## {n}: {len(rows)} {e} ({time.time()-t0:.0f}s)")
    for r in rows: print("|".join([r["deadline"], r["fit"], r["title"][:110], r["note"][45:], r["url"], r["why"][:90]]))
rows = c.madgex("Chronicle of Higher Education", "https://jobs.chronicle.com/jobsrss/"); print("chronicle", len(rows))
for u in ["https://www.nordforsk.org/calls", "https://www.vr.se/english/applying-for-funding/calls-and-decisions.html", "https://formas.se/en/start-page/apply-for-funding/all-calls.html", "https://forte.se/en/funding/funding-opportunities",
          "https://www.cancerfonden.se/forskning", "https://www.cancerfonden.se/for-forskare", "https://www.hjart-lungfonden.se/forskning/", "https://www.hjart-lungfonden.se/for-forskare/", "https://www.hjarnfonden.se/forskning/for-forskare/", "https://www.sls.se/vetenskap/sok-anslag",
          "https://www.cost.eu/funding/open-call-a-simple-one-step-application-process/", "https://www.cost.eu/funding/", "https://www.interregaurora.eu/", "https://www.dfg.de/en/research-funding/funding-opportunities/funding", "https://www.snf.ch/en/bdZnPuKZmtIoMs84/page/funding/international",
          "https://www.nordicinnovation.org/funding-opportunities", "https://www.jsps-sto.com/", "https://www.jsps.go.jp/english/e-fellow/", "https://www.stint.se/en/funding/external-programmes/jsps-postdoctoral-fellowship-program/", "https://www.kva.se/en/research-funding/"]:
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": c.UA}), timeout=40) as r: print(r.status, u, r.geturl() if r.geturl() != u else "")
    except Exception as e: print("ERR", u, e)

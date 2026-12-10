import importlib.util, re
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
tests = ["https://euraxess.ec.europa.eu/jobs/search?keywords=assistant+professor",
         "https://euraxess.ec.europa.eu/jobs/search?keywords=assistant+professor&page=0&sort%5Bname%5D=created&sort%5Bdirection%5D=DESC",
         "https://www.jobs.ac.uk/search/?keywords=tenure+track", "https://kth.varbi.com/what:rssfeed/", "https://forte.se/en/funding/funding-opportunities",
         "https://jobs.sciencecareers.org/jobsrss/?page=1", "https://jobs.chronicle.com/jobsrss/?page=1",
         "https://jobs.sciencecareers.org/job/680808/x/", "https://jobs.chronicle.com/job/38062931/assistant-professor/",
         "https://www.nature.com/naturecareers/jobsrss/?page=1", "https://www.timeshighereducation.com/unijobs/jobsrss/?page=1"]
for u in tests:
    ok = c.allowed(u)
    print("ALLOWED" if ok else "BLOCKED", u)
for u in tests[:2] + tests[7:9]:
    try:
        import urllib.request
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": c.UA, "Accept": "*/*"}), timeout=60) as r:
            t = r.read().decode("utf-8", "replace")
            print("GET", u, r.status, len(t), "titles", t.count("ecl-content-block__title"), "validThrough", re.findall(r'"validThrough"\s*:\s*"([^"]+)', t)[:1])
            print("   <title>", re.findall(r"<title>(.*?)</title>", t, re.S)[:1], "challenge:", bool(re.search(r"captcha|awswaf|challenge-platform|are you a robot", t, re.I)))
    except Exception as e:
        print("GET", u, "ERR", e)

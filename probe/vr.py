import re, urllib.request
UA = "Mozilla/5.0 (compatible; open-calls-tracker/1.0; +https://github.com/Khan-Mohammad-Habibullah/Job-and-Funding)"
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "*/*"}), timeout=60) as r:
        return r.read().decode("utf-8", "replace")
for u in ["https://www.vr.se/english/applying-for-funding/calls-and-decisions.html", "https://www.vr.se/english/applying-for-funding/calls.html", "https://www.vr.se/robots.txt"]:
    try:
        t = get(u)
        print("OK", u, len(t), "states:", len(re.findall("registerInitialState", t)))
        print("links:", sorted(set(re.findall(r'href="(/english/applying-for-funding/calls[^"]*)"', t)))[:25])
        for m in list(re.finditer("registerInitialState", t))[:8]:
            print("STATE:", re.sub(r"\s+", " ", t[m.start():m.start()+700]))
        i = t.find("/calls/20")
        print("AT", i, re.sub(r"\s+", " ", t[max(i-600,0):i+900]) if i > 0 else "")
    except Exception as e:
        print("ERR", u, e)

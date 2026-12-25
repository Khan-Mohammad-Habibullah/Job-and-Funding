import importlib.util, re, json, urllib.request, urllib.error, concurrent.futures as cf
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
s = open("index.html").read(); j = s.index("const DATA = ") + len("const DATA = ")
d, _ = json.JSONDecoder().raw_decode(s[j:])
urls = []
for k, col in (("jobs", 7), ("jobsWorld", 7), ("funding", 6), ("fundingWorld", 6)):
    for r in d[k]:
        for u in r[col].split(" and "):
            if u not in urls: urls.append(u)
def status(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": c.UA, "Accept": "*/*"}), timeout=40) as r:
            t = r.read().decode("utf-8", "replace")
            title = c.clean((re.search(r"<title[^>]*>(.*?)</title>", t, re.S) or [0, ""])[1], 90)
            return f"{r.status} {u} -> {r.geturl() if r.geturl() != u else 'same'} | {title}"
    except urllib.error.HTTPError as e: return f"{e.code} {u}"
    except Exception as e: return f"ERR {u} {type(e).__name__} {str(e)[:60]}"
with cf.ThreadPoolExecutor(8) as ex:
    for line in ex.map(status, urls): print(line)
print("=== forte robots")
for u in ("https://forte.se/robots.txt", "https://euraxess.ec.europa.eu/robots.txt"):
    try: print(c.fetch(u)[:1500])
    except Exception as e: print("ERR", u, e)
print("=== chronicle pages")
for p in range(1, 16):
    try:
        t = c.fetch(f"https://jobs.chronicle.com/jobsrss/?keywords=assistant+professor&page={p}")
        it = re.findall(r"<item[ >].*?</item>", t, re.S)
        ds = re.findall(r"<pubDate>(.*?)</pubDate>", t)
        print(p, len(it), ds[:1], ds[-1:])
        if not it: break
    except Exception as e: print(p, "ERR", e)

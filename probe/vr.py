import importlib.util, re, html, urllib.parse as up, collections
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
def get(u):
    try:
        t = c.get_page(u); print("OK", u, len(t)); return t
    except Exception as e:
        print("ERR", u, type(e).__name__, str(e)[:100]); return ""
sq = lambda s: re.sub(r"\s+", " ", s)
x = get("https://www.vr.se/4.4f3e672a18df2c1c2d21dbef/12.4f3e672a18df2c1c2d21dbff.portlet?state=rss&sv.contenttype=text/xml;charset=UTF-8")
items = re.findall(r"<item>.*?</item>", x, re.S)
print(sq(items[0])[-900:])
f = lambda it, t: c.clean((re.search(rf"<{t}>(.*?)</{t}>", it, re.S) or [0, ""])[1], 110)
tags = collections.Counter(re.findall(r"<([a-zA-Z]+)>", x)); print(tags)
for it in items: print("|".join([f(it, "status"), f(it, "title"), f(it, "link")[-60:]] + [f"{t}={f(it, t)}" for t in tags if re.search("date|period|open|clos|time", t, re.I) and t != "pubDate"]))
for u, key in [("https://www.nordforsk.org/calls", "/calls/"), ("https://www.stint.se/en/our-programmes/", "Last day"), ("https://www.stint.se/en/", "Last day"),
               ("https://kaw.wallenberg.org/en/funding-guide/calls", "/calls/"), ("https://strategiska.se/en/call-for-proposals/", "Last date"),
               ("https://www.nordforsk.org/calls/towards-health-equality-transdisciplinary-research-womens-health", "eadline"),
               ("https://www.nordicinnovation.org/funding-opportunities", "eadline")]:
    t = get(u); pos = [m.start() for m in re.finditer(key, t)]
    print("   hits", len(pos))
    for i in pos[2:5] if key == "/calls/" else pos[:3]: print("   ...", sq(t[max(0, i-500):i+400]))
for u in ["https://formas.se/robots.txt", "https://formas.se/sitemapindex.xml", "https://formas.se/sitemap.xml", "https://formas.se/sitemap1.xml.gz"]:
    t = get(u); print(t[:500])
t = get("https://formas.se/en/start-page/apply-for-funding/all-calls/calls/2026-12-04-career-grant-for-early-career-researchers.html")
for m in list(re.finditer(r"(?i)open(s|ing)|clos(es|ing)|deadline", t))[:12]: print("   F", sq(c.clean(t[max(0, m.start()-150):m.start()+250])))
t = get("https://formas.se/en/start-page/apply-for-funding/all-calls.html")
for m in re.findall(r'(https?://[^"\' ]*(?:rss|portlet|webapp|appresource|rest-api)[^"\' ]*|/(?:rest-api|appresource|webapp-files)[^"\' ]*)', t)[:15]: print("   A", m[:180])

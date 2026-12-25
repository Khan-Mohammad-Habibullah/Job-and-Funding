import importlib.util, re, gzip, urllib.request, time
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
raw = urllib.request.urlopen(urllib.request.Request("https://formas.se/sitemap1.xml.gz", headers={"User-Agent": c.UA}), timeout=60).read()
t = (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace")
u = re.findall(r"<loc>([^<]+)</loc>", t); print(len(u))
calls = [x for x in u if re.search(r"/calls/20\d\d-", x)]; print(len(calls)); print("\n".join(sorted(calls, key=lambda x: re.search(r"/calls/(20\S{8})", x).group(1))[-25:]))
sq = lambda s: re.sub(r"\s+", " ", s)
for x in ["https://formas.se/en/start-page/apply-for-funding/all-calls/calls/2026-12-04-career-grant-for-early-career-researchers.html"] + sorted([y for y in calls if "/en/" in y], key=lambda x: re.search(r"/calls/(20\S{8})", x).group(1))[-2:]:
    p = c.get_page(x); m = re.search(r"<main.*?</main>", p, re.S) or re.search(r"<body.*", p, re.S)
    print("==", x); print(c.clean(re.sub(r"<(script|style).*?</\1>", " ", m.group(0), flags=re.S))[:1800])
for x in ["https://www.vr.se/english/applying-for-funding/calls/2026-11-11-starting-grant-within-natural-and-engineering-sciences.html",
          "https://www.vr.se/english/applying-for-funding/calls/2026-10-19-project-grant-for-international-research-collaboration-within-antimicrobial-resistance-eup-ohamr.html",
          "https://www.vr.se/english/applying-for-funding/calls/2026-11-11-research-project-grant-within-humanities-and-social-sciences.html"]:
    p = c.get_page(x); i = p.find("<h1"); print("==", x); print(sq(p[i-1200:i+900])); time.sleep(1)
for x in ["https://kaw.wallenberg.org/en/funding-guide/calls"]:
    p = c.get_page(x)
    print(sq(c.clean(re.search(r"<main.*?</main>", p, re.S).group(0)))[:3000])
    i = p.find("pretty-date__day"); print(sq(p[i-2600:i+900]))

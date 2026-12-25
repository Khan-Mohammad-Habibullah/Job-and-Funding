import importlib.util, re, html, urllib.parse as up
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
def go(u, pat=None, n=25, show=0):
    try:
        t = c.get_page(u)
    except Exception as e:
        print("ERR", u, type(e).__name__, str(e)[:100]); return ""
    print("OK", u, len(t), c.clean((re.search(r"<title[^>]*>(.*?)</title>", t, re.S) or [0, ""])[1], 80))
    if pat:
        links = {}
        for h, x in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t, re.S):
            if re.search(pat, h + " " + c.clean(x), re.I): links.setdefault(up.urljoin(u, html.unescape(h)), c.clean(x, 90))
        for k, v in list(links.items())[:n]: print("    ", k, "|", v)
    if show: print(t[:show])
    return t
t = go("https://www.vr.se/english/applying-for-funding/calls-and-decisions/calls-as-rss-feed.html", r"rss|feed|12\.")
for f in sorted(set(up.urljoin("https://www.vr.se/", html.unescape(x)) for x in re.findall(r'(?:href|src)="([^"]*(?:rss|feed|\.xml)[^"]*)"', t, re.I)))[:6]:
    print("FEED?", f)
    x = go(f)
    if "<item" in x or "<entry" in x:
        items = re.findall(r"<(?:item|entry)[ >].*?</(?:item|entry)>", x, re.S)
        print("  items", len(items)); print(items[0][:1500]); print(items[1][:900] if len(items) > 1 else "")
go("https://www.vr.se/english/applying-for-funding/calls-and-decisions.html", r"/calls/20|calls", 40)
go("https://www.vr.se/english/applying-for-funding.html", r"call", 20)
t = go("https://formas.se/en/start-page/apply-for-funding/all-calls.html", r"/calls/20|rss|feed", 40)
i = t.find("/calls/20"); print("FORMAS CONTEXT", re.sub(r"\s+", " ", t[max(0, i-700):i+900]) if i > 0 else "none", "portlets", re.findall(r'(?:ajax|search|soleil|elastic)[^"\' ]{0,80}', t, re.I)[:10])
go("https://formas.se/en/start-page/apply-for-funding/different-types-of-financing/career-grant-for-early-career-researchers.html", r"/calls/", 10)
t = go("https://www.rj.se/en/funding/", r"/funding/.+20", 20)
i = t.find("Call opens"); print("RJ CONTEXT", re.sub(r"\s+", " ", t[max(0, i-1200):i+900]))
go("https://strategiska.se/en/call-for-proposals/", r"call|proposal|apply", 15)
go("https://forte.se/en/funding/funding-opportunities")
for u, p in [("https://www.nordforsk.org/", r"call|fund"), ("https://www.hfsp.org/", r"funding"), ("https://www.dfg.de/en", r"international|weave"),
             ("https://www.snf.ch/en", r"international|weave|lead"), ("https://www.cost.eu/", r"call|open|stsm|short"), ("https://www.cancerfonden.se/", r"forsk|research"),
             ("https://www.hjart-lungfonden.se/", r"forsk|research|anslag"), ("https://www.hjarnfonden.se/", r"forsk|research|anslag|stipend"), ("https://www.sls.se/", r"stipend|anslag|english|fond"),
             ("https://www.interregnord.com/", r"call|fund|sök"), ("https://www.nordicinnovation.org/", r"fund|call"), ("https://www.kva.se/en/", r"grant|fund|scholar|stipend"),
             ("https://www.swgc.org/", r"fellow|stipend|grant|anslag"), ("https://www.stint.se/en/", r"funding|programme|grant|call"), ("https://kaw.wallenberg.org/en", r"apply|call|fellow|postdoc")]:
    go(u, p, 14)

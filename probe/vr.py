import importlib.util, re, time
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
sq = lambda s: re.sub(r"\s+", " ", s)
txt = lambda t: c.clean(re.sub(r"<(script|style)\b.*?</\1>", " ", t, flags=re.S))
def get(u):
    try: t = c.get_page(u, tries=2); print("\nOK", u, len(t)); return t
    except Exception as e: print("\nERR", u, type(e).__name__, str(e)[:90]); return ""
def around(u, pat, n=4, w=160):
    t = txt(get(u))
    for m in list(re.finditer(pat, t))[:n]: print("   ..", t[max(0, m.start()-w):m.end()+w])
around("https://www.embo.org/funding/fellowships-grants-and-career-support/postdoctoral-fellowships/", r"(?i)deadline|cut-?off|january|july 2027")
for u in ("https://brancoweissfellowship.org/", "https://brancoweissfellowship.org/fellowship.html"): around(u, r"(?i)january|deadline|2027")
around("https://phdfinder.com/2026/12/17/netherlands-faculty-positions-in-software-engineering-at-tu-e/", r"(?i)24 january|official|apply", 5)
t = get("https://phdfinder.com/2026/12/17/netherlands-faculty-positions-in-software-engineering-at-tu-e/"); print([x for x in re.findall(r'href="([^"]+)"', t) if "tue" in x][:8])
around("https://freehire.me/jobs/tenure-track-assistant-professor-in-computer-science-technical-university-of-denmark-wzllbzjq", r"(?i)7 february|applications? close", 3)
around("https://www.informatics-europe.org/services/informatics-job-platform/item/assistant-professor-in-computer-science-at-aalto-university.html", r"(?i)january 31|31 january", 3)
around("https://www.egu.eu/jobs/8894/", r"(?i)26 january", 2); around("https://akadeus.com/announcement/10023", r"(?i)february 15", 2)
around("https://careers.nus.edu.sg/job/Assistant-Professor%2C-School-of-Computing/30627-en_GB", r"(?i)deadline|review|consider", 4)
around("https://academicjobsonline.org/ajo/PennState/CSE/TT", r"(?i)deadline", 2)
t = get("https://cscan-infocan.ca/?post_type=job_listing"); i = t.find("job_listing"); 
for m in list(re.finditer(r'<article.*?</article>', t, re.S))[:2]: print("  ART", sq(m.group(0))[:900])
print("  pages", sorted(set(re.findall(r'href="([^"]*paged?[=/]\d+[^"]*)"', t)))[:6], "feeds", re.findall(r'href="([^"]*feed[^"]*)"', t)[:6])
f = get("https://cscan-infocan.ca/?feed=job_feed"); print(sq(f)[:1800], len(re.findall("<item>", f)))
for u in ("https://cscan-infocan.ca/job/university-of-alberta-168-tenure-track-position-in-computer-systems-for-ai-and-high-performance-computing/", "https://cscan-infocan.ca/job/university-of-alberta-168-tenure-track-position-in-ai-for-health/"): around(u, r"(?i)closes?:|deadline|apply by|review of applications", 4)
t = get("https://www.informatics-europe.org/services/informatics-job-platform.html"); print("  items", len(set(re.findall(r'href="([^"]*/item/[^"]+)"', t)))); i = t.find("/item/"); print(sq(t[max(0,i-900):i+1300]))
t = get("https://academicjobsonline.org/ajo?joblist-0-0-0-0---0-p--"); print(sq(txt(t))[:900])
t = get("https://academicjobsonline.org/robots.txt"); print(t[:800])

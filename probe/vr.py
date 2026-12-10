import importlib.util, re, html, time
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
def look(u):
    t = re.sub(r"\s+", " ", c.get_page(u))
    titles = re.findall(r'<h3 class="ecl-content-block__title">\s*<a href="(/jobs/\d+)"[^>]*>\s*(?:<span>)?(.*?)<', t)
    print("URL", u, "allowed", c.allowed(u), "n", len(titles))
    for h, x in titles[:10]: print("   ", h, x[:80])
    return t
import urllib.request
print([l for l in c.fetch("https://euraxess.ec.europa.eu/robots.txt").splitlines() if "delay" in l.lower() or "search" in l.lower() or "page" in l.lower()])
for u in ["https://euraxess.ec.europa.eu/jobs/search?page=1", "https://euraxess.ec.europa.eu/jobs/search?page=2",
          "https://euraxess.ec.europa.eu/jobs/search?f%5B0%5D=job_research_profile%3A447", "https://euraxess.ec.europa.eu/jobs/search?page=60"]:
    time.sleep(10)
    look(u)

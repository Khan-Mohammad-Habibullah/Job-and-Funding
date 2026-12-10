import importlib.util, re, html, time
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
def look(u):
    t = re.sub(r"\s+", " ", c.get_page(u))
    titles = re.findall(r'<h3 class="ecl-content-block__title">\s*<a href="(/jobs/\d+)"[^>]*>\s*(?:<span>)?(.*?)<', t)
    print("URL", u, "allowed", c.allowed(u), "n", len(titles))
    for h, x in titles[:10]: print("   ", h, x[:80])
    return t
t = look("https://euraxess.ec.europa.eu/jobs/search")
print("FORMS", re.findall(r"<form[^>]*>", t)[:6])
print("INPUTS", [x for x in re.findall(r'<(?:input|select)[^>]*name="([^"]+)"', t)][:30])
print("LINKS", sorted(set(html.unescape(x) for x in re.findall(r'href="([^"]*(?:\?|&amp;)(?:f%5B|f\[|page=)[^"]*)"', t)))[:25])
for u in ["https://euraxess.ec.europa.eu/jobs/search?keywords=assistant+professor&page=1",
          "https://euraxess.ec.europa.eu/jobs/search?f%5B0%5D=keywords%3Aassistant%20professor",
          "https://euraxess.ec.europa.eu/jobs/search?f%5B0%5D=keywords%3Aassistant%20professor&page=1"]:
    time.sleep(3)
    look(u)

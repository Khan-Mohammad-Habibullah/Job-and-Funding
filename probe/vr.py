import importlib.util, re, json, time
spec = importlib.util.spec_from_file_location("c", "scripts/collect.py"); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
for k, (u, org, title) in enumerate(json.load(open("probe/jacuk.json"))):
    try: t = c.get_page(u)
    except Exception as e: print("ERR", u, e); continue
    print(org, "|", title, "|", u, "| country", re.findall(r'"addressCountry"\s*:\s*("[^"]*"|\{[^}]*\})', t)[:2], "| through", re.findall(r'"validThrough"\s*:\s*"([^"]+)"', t)[:1])
    if k == 0: 
        i = t.find("jobLocation"); print("   ", re.sub(r"\s+", " ", t[i-50:i+500]))
        for m in re.finditer(r"Location:", t): print("   L", re.sub(r"\s+", " ", t[m.start()-100:m.start()+250]))
    time.sleep(1.5)

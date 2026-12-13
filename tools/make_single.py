#!/usr/bin/env python3
"""index.html + frames/sd  ->  onizleme.html  (tek dosya, klasor gerektirmez)
Onizleme / dosya goruntuleyiciler icindir. AWS'ye yuklemek icin index.html + frames/ kullanin.
Usage: python3 make_single.py <site_dir> <out_file>"""
import base64, json, os, sys

site, out = sys.argv[1], sys.argv[2]
html = open(os.path.join(site, "index.html"), encoding="utf-8").read()
man = json.load(open(os.path.join(site, "frames", "manifest.json")))
frames = []
for i in range(1, man["count"] + 1):
    b = open(os.path.join(site, "frames", "sd", f"{i:04d}.webp"), "rb").read()
    frames.append("data:image/webp;base64," + base64.b64encode(b).decode())
poster = "data:image/jpeg;base64," + base64.b64encode(open(os.path.join(site, "frames", "poster.jpg"), "rb").read()).decode()

data = ("<script>window.__MANIFEST=" + json.dumps(man) + ";window.__FRAMES=" + json.dumps(frames) + ";</script>\n")
html = html.replace('<link rel="preload" as="image" href="frames/poster.jpg">\n', "")
html = html.replace("url(frames/poster.jpg)", f"url({poster})")
html = html.replace("<script>\n(() => {", data + "<script>\n(() => {", 1)
open(out, "w", encoding="utf-8").write(html)
print(out, round(os.path.getsize(out) / 1e6, 1), "MB")

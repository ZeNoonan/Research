# Regenerates standalone.html from index.html with all three datasets inlined.
from pathlib import Path

here = Path(__file__).resolve().parent
html = (here / 'index.html').read_text()
team = (here / 'data/teams_of_the_week_2026.json').read_text().strip()
hotw = (here / 'data/hurlers_of_the_week_2026.json').read_text().strip()
allstars = (here / 'data/allstars_2026.json').read_text().strip()

start = html.index("Promise.all([")
# The data loading ends where the filter listeners start: keep this marker in step with index.html.
end = html.index("['weekFilter','countyFilter','search']", start)
inline = ("const d = " + team + ";\n"
          "const h = " + hotw + ";\n"
          "const a = " + allstars + ";\n"
          "boot(d, h, a);\n\n")
out = html[:start] + inline + html[end:]
out = out.replace('<title>Hurling Team of the Week 2026</title>',
                  '<title>Hurling Team of the Week 2026 (standalone)</title>')
(here / 'standalone.html').write_text(out)
print("standalone rebuilt:", len(out), "bytes")
for must in ["renderHotw", "renderAllStars", "boot(d, h, a)", "PwC All-Stars"]:
    print("  has", must, ":", must in out)
print("  no live fetch left:", "fetch(" not in out)

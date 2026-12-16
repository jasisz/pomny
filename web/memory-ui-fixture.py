"""Build an offline browser fixture from real small-stack snapshots. Run from the worktree root."""
import json
import sys
from pathlib import Path

snapshots = {}
snapshot_source = Path(sys.argv[2] if len(sys.argv) > 2 else "reports/number-caps")
paths = sorted(snapshot_source.glob("after-*.txt")) if snapshot_source.is_dir() else [snapshot_source]
for path in paths:
    for line in path.read_text().splitlines():
        if line.startswith("== "):
            name = line[3:]
            snapshots[name] = []
        elif line.startswith(("initial ", "after ")):
            snapshots[name].append(json.loads(line[line.index("{"):]))
page = Path("web/page.html").read_text()
css = page.split("<style>")[1].split("</style>")[0]
panel = page[page.index("// A small keyed tree"):page.index("// thing: what it happens")]
tests = Path("web/memory-ui-check.js").read_text()
fixture = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>""" + css + """body{display:block;width:390px}#stage{width:100%;margin:0}#result{font:12px monospace;white-space:pre-wrap;padding:10px}</style>
<pre id="result">Running</pre><section id="stage"><div id="kept"><h2>What Pomny remembers</h2><p id="where"></p><ul id="memory"></ul></div></section><script>
const snapshots=""" + json.dumps(snapshots, ensure_ascii=True).replace("<", "\\u003c") + """;
const examples=Object.keys(snapshots).map(name=>({name,text:name}));
const $=id=>document.getElementById(id),el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
let now={},asked="boxes",base="",acting=false;
const params=new URLSearchParams(location.search);document.documentElement.style.colorScheme=params.get("theme")||"light";
""" + panel + tests + "</script>"
output = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/pomny-memory-ui.html")
output.write_text(fixture)
print(output)

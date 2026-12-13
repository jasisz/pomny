"""Builds the page: one file, with the engine from aver/ inside.

python3 web/build.py AVER
"""
import base64
import json
import subprocess
import sys
import tempfile
from pathlib import Path

WEB = Path(__file__).resolve().parent
ROOT = WEB.parent
EXAMPLES = [ROOT / "examples/fridge.pomny", ROOT / "examples/marriage.pomny", ROOT / "examples/purse.pomny", ROOT / "examples/cards.pomny", ROOT / "examples/wedding.pomny", ROOT / "examples/grammar.pomny", ROOT / "examples/bank.pomny", ROOT / "examples/robot.pomny"]

with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.argv[1], "compile", "web.av", "--module-root", ".", "--target", "wasm-gc", "--optimize", "size", "-o", d], cwd=ROOT / "aver", check=True, stdout=subprocess.DEVNULL)
    wasm = (Path(d) / "web.optimized.wasm").read_bytes()

logo = (ROOT / "assets/logo-light.svg").read_text().replace("#23305A", "currentColor")
examples = json.dumps([{"name": f.stem, "text": f.read_text().strip() + "\n"} for f in EXAMPLES]).replace("<", "\\u003c")
page = (WEB / "page.html").read_text()
for mark, what in {"/*ICON*/": base64.b64encode((ROOT / "assets/icon.svg").read_bytes()).decode(), "<!--LOGO-->": logo, "/*EXAMPLES*/": examples, "/*WASM*/": base64.b64encode(wasm).decode()}.items():
    assert mark in page, mark
    page = page.replace(mark, what)
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/index.html").write_text(page)
print(f"docs/index.html: {len(page) // 1024} KB, the engine {len(wasm) // 1024} KB")

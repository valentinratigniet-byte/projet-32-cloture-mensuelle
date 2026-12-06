"""Rend chaque .bpmn en SVG et PNG avec bpmn-js (le moteur de bpmn.io), dans Chrome sans fenêtre.
Usage : python bpmn/rendre.py CHEMIN/VERS/bpmn-viewer.production.min.js
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
viewer = Path(sys.argv[1]).read_text(encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    for f in sorted(ICI.glob("*.bpmn")):
        pg = b.new_page(viewport={"width": 2600, "height": 900}, device_scale_factor=1.5)
        pg.set_content('<div id="c" style="width:2600px;height:900px"></div>')
        pg.add_script_tag(content=viewer)
        svg = pg.evaluate("""async xml => { const v = new BpmnJS({container: '#c'});
            const r = await v.importXML(xml); if (r.warnings.length) console.log(JSON.stringify(r.warnings.map(w => w.message)));
            v.get('canvas').zoom('fit-viewport'); return (await v.saveSVG()).svg; }""", f.read_text(encoding="utf-8"))
        f.with_suffix(".svg").write_text(svg, encoding="utf-8")
        pg.set_content(f'<body style="margin:0;background:#fff">{svg}</body>')
        pg.locator("svg").first.screenshot(path=str(f.with_suffix(".png")))
        print(f.name, "->", f.with_suffix(".svg").name, f.with_suffix(".png").name)
    b.close()

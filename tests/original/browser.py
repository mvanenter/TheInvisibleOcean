from playwright.sync_api import sync_playwright
import http.server, threading, functools,sys
from pathlib import Path
class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        self.path=self.path.removeprefix('/repository')
        super().do_GET()
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory='WebApp'))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as w:
    b=w.chromium.launch(channel='msedge',headless=True)
    p=b.new_page()
    if 'portal' in sys.argv:
        p.goto('https://globalfishingwatch.org/data-download/datasets/public-fishing-effort',wait_until='domcontentloaded')
        p.wait_for_timeout(8500)
        print(p.locator('body').inner_text()[:4000])
    else:
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        p.on('response',lambda r:errors.append(r.url) if r.status>=400 else None)
        for base in ('','/repository'):
            p.goto(f'http://127.0.0.1:{server.server_port}{base}/')
            p.wait_for_selector('.leaflet-overlay-pane canvas')
            p.select_option('select','South Pacific')
            p.wait_for_timeout(600)
            assert p.locator('.leaflet-overlay-pane canvas').first.is_visible()
            assert p.evaluate("()=>map.getZoom()===3 && [...Object.values(map._layers)].some(x=>x.feature)")
            print(base+' map and regional control OK')
        assert not errors,errors
    b.close()
server.shutdown()


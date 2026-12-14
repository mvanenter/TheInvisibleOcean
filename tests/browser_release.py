from playwright.sync_api import sync_playwright
import http.server, threading, functools,sys
from pathlib import Path
class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        self.path=self.path.removeprefix('/TheInvisibleOcean')
        super().do_GET()
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory='docs'))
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
        for base in ('','/TheInvisibleOcean'):
            p.goto(f'http://127.0.0.1:{server.server_port}{base}/')
            p.wait_for_function('ready===true',timeout=90000)
            p.wait_for_timeout(400)
            assert p.evaluate('meta.n>100000 && meta.totals.length===12')
            p.screenshot(path='assets/world'+base.replace('/','')+'.png')
            p.select_option('select',index=1)
            p.wait_for_timeout(600)
            p.check('#hot')
            p.check('#limits')
            p.wait_for_function("limits && map.hasLayer(limits) && limits.getLayers().length>0")
            p.wait_for_timeout(300)
            assert p.evaluate("map.getZoom()===6")
            p.screenshot(path='assets/regional.png')
            pos=p.evaluate("""()=>{let w=hit.width,h=hit.height;
                let img=pick.getImageData(0,0,w,h).data;
                for(let y=Math.floor(h/4);y<h*.75;y+=2)for(let x=Math.floor(w/4);x<w*.75;x+=2){
                let j=(y*w+x)*4;if(img[j+3]===255&&img[j+7]===255&&img[j+4*w+3]===255)return [x/2,y/2]}}""")
            assert pos
            p.locator('#map').click(position={'x':pos[0],'y':pos[1]})
            p.wait_for_selector('.leaflet-popup-content',timeout=4000)
            p.screenshot(path='assets/detail.png')
            p.locator('.chart').click()
            assert p.evaluate('+slider.value>0')
            p.click('#annual')
            assert p.evaluate('+slider.value===0')
            p.check('#hot')
            p.click('#seasons')
            p.wait_for_function('+slider.value===14')
            p.click('#seasons')
            assert p.evaluate("document.querySelector('#when').textContent.includes('MAM') && seasonData.length===4*meta.n")
            p.click('#annual')
            p.click('#play')
            p.wait_for_function('+slider.value===1')
            p.click('#play')
            p.set_viewport_size({'width':390,'height':844})
            p.wait_for_timeout(600)
            assert p.evaluate("document.documentElement.scrollWidth<=390 && map.getSize().x>300")
            p.screenshot(path='assets/mobile.png')
            p.set_viewport_size({'width':1280,'height':720})
            print(base+' OK',p.evaluate('[meta.n,meta.hot,meta.annual]'))
        assert not errors,errors
    b.close()
server.shutdown()


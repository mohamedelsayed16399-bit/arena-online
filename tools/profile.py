import threading, http.server, functools, os, json, re
from playwright.sync_api import sync_playwright
ROOT = os.environ.get('ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB = re.search(r'STUB = r"""(.*?)"""', open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tools/sim.py')).read(), re.S).group(1)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
errs=[]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
                          args=["--use-angle=swiftshader","--enable-unsafe-swiftshader","--no-sandbox"])
    pg = b.new_page(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg.add_init_script(STUB)
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load", timeout=60000)
    pg.wait_for_timeout(1200)
    out = pg.evaluate("""() => {
      document.querySelectorAll('.screen').forEach(s=>s.classList.remove('active'));
      document.getElementById('screen-game').classList.add('active');
      ArenaGame.start({db:window.__fakeDb,roomCode:'SIM1',host:true,seed:9,
        me:{uid:'simuser1',name:'بطل',avatar:'🦊',color:2,joinedAt:Date.now()},
        endsAt:Date.now()+180000,mode:'classic',onFeed:()=>{},onHud:()=>{}});
      const G=ArenaGame; G.myX=1100; G.myY=1100;
      G.players={p2:{name:'سارة',avatar:'🦁',color:0,x:960,y:980,tx:960,ty:980,angle:.7,hp:75,alive:true},
                 p3:{name:'كريم',avatar:'🐺',color:3,x:1260,y:1020,tx:1260,ty:1020,angle:2.6,hp:45,alive:true}};
      G.pickups={a:{x:1010,y:1180,t:'hp'}}; G.barrels=[{x:930,y:1130,hp:2,dead:false}];
      const time=(fn,n)=>{const t0=performance.now();for(let i=0;i<n;i++)fn();return Math.round((performance.now()-t0)/n*10)/10;};
      const drawMs=time(()=>G.draw(),20);
      const tickMs=time(()=>G.tick(0.016),20);
      const groundMs=G.drawGround?time(()=>{const c=G.ctx;c.save();c.translate(-G.cam.x,-G.cam.y);G.drawGround(c);c.restore();},20):-1;
      return {drawMs,tickMs,groundMs,props:(G.props||[]).length,obstacles:G.obstacles.length,canvas:[G.canvas.width,G.canvas.height]};
    }""")
    print(json.dumps(out)); print("PAGEERRORS:",errs)
    b.close()
srv.shutdown()

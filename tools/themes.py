import threading, http.server, functools, os, re, json
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB = re.search(r'STUB = r"""(.*?)"""', open(os.path.join(ROOT,'tools/sim.py')).read(), re.S).group(1)
srv = http.server.ThreadingHTTPServer(("127.0.0.1",0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
                        args=["--use-angle=swiftshader","--enable-unsafe-swiftshader","--no-sandbox"])
    pg=b.new_page(viewport={"width":390,"height":844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    pg.add_init_script(STUB)
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load", timeout=60000)
    pg.wait_for_timeout(1000)
    names=[]
    import sys
    for seed in [int(x) for x in sys.argv[1:]] or range(9,18):
        name=pg.evaluate("""(seed)=>{
          document.querySelectorAll('.screen').forEach(s=>s.classList.remove('active'));
          document.getElementById('screen-game').classList.add('active');
          if(ArenaGame.running) ArenaGame.stop();
          ArenaGame.start({db:window.__fakeDb,roomCode:'SIM1',host:true,seed,
            me:{uid:'simuser1',name:'بطل',avatar:'🦊',color:2,joinedAt:Date.now()},
            endsAt:Date.now()+180000,mode:'classic',onFeed:()=>{},onHud:()=>{}});
          const G=ArenaGame; G.myX=1100;G.myY=1100;G.myAngle=-0.5;G.protectedUntil=0;
          G.players={};
          G.bots=[{id:'bot99',name:'👑 الزعيم',boss:true,x:1245,y:985,hp:210,max:300,alive:true,angle:2.7,color:1,phase:0,lastFire:1e15,respawnAt:0},
                  {id:'bot1',name:'🎯 قناص',cls:'sniper',av:'🎯',x:1000,y:1240,hp:80,max:100,alive:true,angle:-1.2,color:3,phase:0,lastFire:1e15,respawnAt:0},
                  {id:'bot0',name:'سارة',av:'🦁',x:985,y:1000,hp:75,max:100,alive:true,angle:.8,color:0,phase:0,lastFire:1e15,respawnAt:0},
                  {id:'bot2',name:'🛡️ دبابة',cls:'tank',av:'🛡️',x:1230,y:1230,hp:160,max:200,alive:true,angle:-2.4,color:5,phase:0,lastFire:1e15,respawnAt:0}];
          G.barrels=[{x:940,y:1140,hp:2,dead:false}];
          G.pickups={a:{x:1040,y:950,t:'hp'}};
          return G.theme.name;
        }""", seed)
        names.append(name)
        pg.wait_for_timeout(450)
        pg.screenshot(path=os.path.join(ROOT,f"screenshots/theme-{seed-9}-{name}.png"), timeout=90000)
    print(json.dumps(names,ensure_ascii=False)); print("PAGEERRORS:",errs)
    b.close()
srv.shutdown()

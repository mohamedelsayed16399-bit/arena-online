import sys, json, threading, http.server, functools, os
from playwright.sync_api import sync_playwright

ROOT = os.environ.get("ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
prefix = sys.argv[1] if len(sys.argv) > 1 else "screenshots/sim"
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 9  # 9%9=0 ليل

handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()

STUB = r"""
window.__writes = [];
function __mk(p){ return {
  child:(c)=>__mk(p+'/'+c),
  on:(e,f)=>f, off:()=>{},
  update:(v)=>{window.__writes.push([p,'update']);return Promise.resolve();},
  set:(v)=>{window.__writes.push([p,'set']);return Promise.resolve();},
  remove:()=>Promise.resolve(),
  transaction:(f)=>{try{f(0);}catch(e){} return Promise.resolve({committed:true});},
  limitToLast:()=>({once:(e,f)=>f({forEach:()=>{},val:()=>null,numChildren:()=>0})}),
  orderByChild:()=>__mk(p),
  once:(e,f)=>{ if(f) f({forEach:()=>{},val:()=>null,numChildren:()=>0}); return Promise.resolve({val:()=>null,forEach:()=>{}}); },
  push:(v)=>{window.__writes.push([p,'push']); const r=__mk(p+'/k'+Math.random()); r.key='k'+Math.floor(Math.random()*1e9);
    r.catch=()=>Promise.resolve(); r.then=(res)=>{ if(res) res({key:r.key}); return Promise.resolve(); }; return r;},
  onDisconnect:()=>({set:()=>{},remove:()=>{}})
};}
window.__fakeDb = { ref:(p)=>__mk(p||'') };
window.firebase = {
  initializeApp:()=>{},
  auth:()=>({ onAuthStateChanged:(cb)=>{ setTimeout(()=>cb({uid:'simuser1'}),10); return ()=>{}; },
              signInAnonymously:()=>Promise.resolve({user:{uid:'simuser1'}}) }),
  database:Object.assign(()=>window.__fakeDb,{ServerValue:{TIMESTAMP:Date.now()}})
};
try{ localStorage.setItem('arena_profile', JSON.stringify({name:'بطل',avatar:'🦊'}));
     localStorage.setItem('arena_tut','1'); localStorage.setItem('arena_sound','off');
     localStorage.setItem('arena_wn','r79'); }catch(e){}
"""

errs, blocked = [], []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome",
                          args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"])
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True,
                    user_agent="Mozilla/5.0 (Linux; Android 14; SM-A165F) AppleWebKit/537.36 Chrome/126 Mobile Safari/537.36")
    pg.add_init_script(STUB)
    def route(r):
        if r.request.url.startswith("http://127.0.0.1"):
            r.continue_()
        else:
            blocked.append(r.request.url.split("?")[0])
            r.abort()
    pg.route("**/*", route)
    pg.on("console", lambda m: errs.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
    pg.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load", timeout=60000)
    pg.wait_for_timeout(1500)
    home = pg.evaluate("() => document.getElementById('screen-home').classList.contains('active')")
    pg.screenshot(path=f"{prefix}-menu.png", timeout=90000)

    # ابدأ جولة كلاسيك بقاعدة وهمية (نفس مسار ArenaGame.start الحقيقي)
    pg.evaluate("""(seed) => {
      document.querySelectorAll('.screen').forEach(s=>s.classList.remove('active'));
      document.getElementById('screen-game').classList.add('active');
      ArenaGame.start({ db: window.__fakeDb, roomCode:'SIM1', host:true, seed,
        me:{uid:'simuser1',name:'بطل',avatar:'🦊',color:2,joinedAt:Date.now()},
        endsAt: Date.now()+180000, mode:'classic', onFeed:()=>{}, onHud:()=>{} });
      const G = ArenaGame;
      G.myX = 1100; G.myY = 1100; G.myAngle = -0.6; G.protectedUntil = 0;
      // لاعبون حقيقيون وهميون + علب + براميل حول المركز
      G.players = {
        p2:{name:'سارة',avatar:'🦁',color:0,x:960,y:980,tx:960,ty:980,angle:0.7,hp:75,alive:true,kills:2,deaths:1},
        p3:{name:'كريم',avatar:'🐺',color:3,x:1260,y:1020,tx:1260,ty:1020,angle:2.6,hp:45,alive:true,kills:1,deaths:2},
        p4:{name:'نور',avatar:'🥷',color:5,x:1180,y:1280,tx:1180,ty:1280,angle:-1.9,hp:100,alive:true,kills:0,deaths:0}
      };
      G.pickups = { a:{x:1010,y:1180,t:'hp'}, b:{x:1210,y:1130,t:'shield'}, c:{x:1080,y:940,t:'rapid'} };
      G.barrels = [ {x:930,y:1130,hp:2,dead:false}, {x:1290,y:1200,hp:1,dead:false} ];
      G.bullets = [ {id:'s1',uid:'p2',x:1010,y:1010,dx:0.8,dy:0.6,age:0,life:1},
                    {id:'s2',uid:'simuser1',x:1150,y:1060,dx:0.83,dy:-0.55,age:0,life:1} ];
    }""", seed)
    pg.wait_for_timeout(700)
    # حركة + ضرب كأول مستخدم (عصا شمال + تصويب)
    start_pos = pg.evaluate("() => [ArenaGame.myX, ArenaGame.myY]")
    pg.evaluate("""() => { const G=ArenaGame; G.joyL={active:true,dx:0.7,dy:-0.7,id:1};
                           G.joyR={active:true,dx:0.83,dy:-0.55,id:2}; }""")
    pg.wait_for_timeout(900)
    pg.evaluate("() => { ArenaGame.joyL.active=false; ArenaGame.joyR.active=false; }")
    pg.wait_for_timeout(250)
    # أعد تمركز المشهد للقطة حاسمة بعد الحركة
    pg.evaluate("""() => { const G=ArenaGame; G.myX=1100; G.myY=1100; G.myAngle=-0.6; G.myHp=100; G.myAlive=true;
      G.players.p2.x=960; G.players.p2.y=980; G.players.p2.tx=960; G.players.p2.ty=980;
      G.players.p3.x=1260; G.players.p3.y=1020; G.players.p3.tx=1260; G.players.p3.ty=1020;
      G.players.p4.x=1180; G.players.p4.y=1280; G.players.p4.tx=1180; G.players.p4.ty=1280;
      G.bullets=[{id:'s3',uid:'simuser1',x:1160,y:1055,dx:0.83,dy:-0.55,age:0,life:1}];
      G.muzzleUntil = performance.now()+400; }""")
    pg.wait_for_timeout(120)
    pg.screenshot(path=f"{prefix}-game.png", timeout=90000)
    # لقطة قريبة: قص حول اللاعب (منتصف الشاشة تقريبًا)
    try:
        from PIL import Image
        im = Image.open(f"{prefix}-game.png")
        im.crop((45, 270, 345, 570)).resize((600, 600), Image.NEAREST).save(f"{prefix}-closeup.png")
    except Exception as e:
        errs.append(f"closeup crop: {e}")

    # وضع الموجات (بوتات + زعيم) — نفس محرك البوتات
    pg.evaluate("""() => { const G=ArenaGame; G.players={}; G.bots=[]; G.botCheckAt=0; G.wave=5; }""")
    pg.wait_for_timeout(1600)
    pg.evaluate("""() => { const G=ArenaGame; G.myHp=100; G.myAlive=true;
      // قرّب البوتات والزعيم من الكاميرا للقطة
      G.bots.forEach((bt,i)=>{ bt.x=1100+Math.cos(i*1.7)*230; bt.y=1100+Math.sin(i*1.7)*230; bt.angle=Math.atan2(1100-bt.y,1100-bt.x); });
      G.myX=1100; G.myY=1100; G.myAngle=0.4; }""")
    pg.wait_for_timeout(150)
    pg.screenshot(path=f"{prefix}-bots.png", timeout=90000)

    # قياس FPS تقريبي + حالة
    fps = pg.evaluate("""() => new Promise(res=>{ let n=0; const t0=performance.now();
      const f=()=>{ n++; if(performance.now()-t0<2000) requestAnimationFrame(f); else res(Math.round(n/2)); };
      requestAnimationFrame(f); })""")
    state = pg.evaluate("""() => { const G=ArenaGame; return {
      running:G.running, theme:G.theme&&G.theme.name, bots:G.bots.length,
      boss:G.bots.some(b=>b.boss), myHp:G.myHp, myAlive:G.myAlive,
      obstacles:G.obstacles.length, writes:window.__writes.length,
      canvas:[G.canvas.width,G.canvas.height] }; }""")
    moved = pg.evaluate("() => [ArenaGame.myX, ArenaGame.myY]")
    b.close()
srv.shutdown()
print(json.dumps({"home_active": home, "start_pos": start_pos, "state": state, "fps_headless": fps,
                  "blocked_external": sorted(set(blocked))}, ensure_ascii=False))
print("ERRORS:", json.dumps(errs, ensure_ascii=False))

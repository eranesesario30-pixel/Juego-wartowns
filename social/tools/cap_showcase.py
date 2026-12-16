"""Clip de 10 s: 4 jugadores con nombres de persona y avatares de diamantes, mitad de partida,
con captura (comer ficha), trampa y ventaja. Determinista: Math.random con semilla.
Uso: python3 cap_showcase.py find <semilla> [tablero]   -> busca una ventana de 10 s con los 3 eventos
     python3 cap_showcase.py rec <semilla> <inicio_ms> [tablero] -> graba 10 s desde ese momento a /tmp/promo/show
"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cap import INIT, route
from playwright.sync_api import sync_playwright

NAMES = {'red': 'Mateo', 'blue': 'Valentina', 'green': 'Santiago', 'yellow': 'Camila'}
AVS = {'red': 'spy1', 'blue': 'spy5', 'green': 'spy13', 'yellow': 'spy15'}   # Samurái, Arquera, Vikingo, Hechicera (50 💎)
STEP = 1000 / 30

SEED = """
(()=>{ let s=%d>>>0; Math.random=function(){ s|=0; s=s+0x6D2B79F5|0; let t=Math.imul(s^s>>>15,1|s); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; })();
"""

SETUP = """(args)=>{
  ['loginScreen','lobbyScreen','betScreen','boardChoiceScreen'].forEach(i=>{const e=document.getElementById(i); if(e) e.style.display='none';});
  if(args.board){ profileStats.unlockedBoards=BOARD_CATALOG.map(b=>b.id); profileStats.equippedBoard=args.board; }
  profileStats.displayName=args.names.red; delete profileStats.photoUrl;
  profileStats.unlockedAvatars=Object.values(args.avs); profileStats.avatarId=args.avs.red;
  window.__ev=[]; const t0=()=>performance.now();
  const oc=onCaptureEvent; onCaptureEvent=function(a,v){ window.__ev.push({t:t0(),k:'cap',c:a.color}); return oc.apply(this,arguments); };
  const cc=celebrateCell; celebrateCell=function(type,color){ window.__ev.push({t:t0(),k:type,c:color}); return cc.apply(this,arguments); };
  startGame('ffa'); players.forEach(p=>{p.isBot=true;p.active=true;});
  try{ renderPlayerCards(); }catch(e){}
  ['blue','green','yellow'].forEach(c=>{ botProfiles[c]={n:args.names[c], a:args.avs[c]}; });
  try{ renderPlayerCards(); }catch(e){}
}"""


def open_page(p, seed, board, dsf=3.2):
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width': 430, 'height': 764}, device_scale_factor=dsf)
    pg.route('**/*', route)
    pg.add_init_script(SEED % seed)
    pg.add_init_script(INIT)
    pg.goto('file:///home/claude/juego-wartowns/index.html?dev=1&lang=es')
    for _ in range(90):
        pg.evaluate("__advance(%f)" % STEP)
    pg.evaluate(SETUP, {'board': board, 'names': NAMES, 'avs': AVS})
    return b, pg


def find(seed, board, max_s=170):
    with sync_playwright() as p:
        b, pg = open_page(p, seed, board, dsf=1)
        t0 = time.time()
        for i in range(int(max_s * 30)):
            pg.evaluate("__advance(%f)" % STEP)
            if i % 150 == 0:
                mx = pg.evaluate("Math.max(...players.map(x=>Math.max(...tokPositions(x))))")
                meta = pg.evaluate("META_INDEX")
                print('t=%.0fs lider=%s/%s  (%.0fs reales)' % (i / 30, mx, meta, time.time() - t0), flush=True)
                ev = pg.evaluate("window.__ev")
                print('   eventos hasta ahora:', [(round(e['t']/1000,1),e['k']) for e in ev][-8:], flush=True)
                if mx >= meta * 0.85: break
        ev = pg.evaluate("window.__ev")
        json.dump(ev, open('/tmp/promo/show_ev_%d.json' % seed, 'w'))
        b.close()
    TR = {'baja', 'vuelva', 'turno'}; AD = {'sube', 'lance'}
    best = None
    for e in ev:
        s = e['t']
        win = [x for x in ev if s - 3000 <= x['t'] <= s + 7000]
        cap = any(x['k'] == 'cap' for x in win); tr = any(x['k'] in TR for x in win); ad = any(x['k'] in AD for x in win)
        if cap and tr and ad:
            best = s - 3000; break
    print('eventos:', [(round(e['t']/1000, 1), e['k'], e['c']) for e in ev][:60])
    print('VENTANA_INICIO_MS:', best)


def rec(seed, start_ms, board, out='/tmp/promo/show'):
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out): os.remove(os.path.join(out, f))
    with sync_playwright() as p:
        b, pg = open_page(p, seed, board)
        n_pre = int(round(start_ms / STEP))
        for i in range(n_pre):
            pg.evaluate("__advance(%f)" % STEP)
        for i in range(300):
            pg.evaluate("__advance(%f)" % STEP)
            pg.screenshot(path='%s/f%04d.jpg' % (out, i), type='jpeg', quality=90)
        ev = pg.evaluate('window.__ev')
        print('EVENTOS_REC:', [(round(e['t']/1000,1), e['k'], e['c']) for e in ev if e['t'] >= start_ms - 500], flush=True)
        b.close()


if __name__ == '__main__':
    cmd = sys.argv[1]; seed = int(sys.argv[2])
    if cmd == 'find':
        find(seed, sys.argv[3] if len(sys.argv) > 3 else 'nb_vikingos')
    else:
        rec(seed, float(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else 'nb_vikingos')

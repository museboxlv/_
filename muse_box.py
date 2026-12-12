#!/usr/bin/env python3
"""
MUSE BOX - site generator + local admin panel (Python 3.8+, NO pip installs needed)

  python muse_box.py build   -> generates the website (index.html, product/, assets/)
  python muse_box.py admin   -> opens the admin panel at http://127.0.0.1:8000
                                (add/edit paintings, prices, photos, then publish)
"""
import base64, html, json, re, subprocess, sys, urllib.parse, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
DATA, IMG = ROOT / "products.json", ROOT / "images"

# ===================== EDIT THESE ===================== #
CFG = dict(
    brand="MUSE BOX", arabic="صندوق الإلهام", artist="Elvina", city="Sharjah, UAE",
    currency="AED",
    show_price=False,                 # <- False = no prices on the website. Set True to show them again
   
    whatsapp="971569357474",          # <- YOUR number: country code + number, no + or spaces
    instagram="muse.box._", tiktok="muse.box", email="",
    tagline="Semi-realistic art with a personal touch",
    about=["Hi! I'm Elvina, an 18-year-old self-taught artist based in Sharjah, UAE. Art is my way of exploring creativity and expressing the things that catch my eye and inspire me.",
           "I have a special love for automotive art, but my inspiration goes far beyond cars. Movies, nature, everyday surroundings and little details that spark my imagination all find their way into my work. My style leans towards semi-realism, with a personal artistic touch rather than aiming for perfect realism.",
           "Through MUSE BOX, I hope to share my perspective, creativity and love for art with others, one artwork at a time."],
    inspirations=["Automotive design and cars", "Nature", "Movies and cinematic visuals", "Everyday surroundings"],
    shipping=[("Within the UAE", "Delivery in 2-5 working days. Flat charge: AED 25 (edit me)."),
              ("Outside the UAE", "Shipping is quoted per order on WhatsApp, based on size and destination. Allow 7-14 working days."),
              ("Packing", "Every artwork is wrapped and boxed with care. Please check it on arrival and message me within 48 hours if anything looks wrong."),
              ("Payment", "After you order on WhatsApp, I confirm availability and share payment details.")],
)
# ====================================================== #

SEED = [
 dict(name="The Ritual", medium="Acrylic on canvas (realism)", size="50 × 60 cm, 3 cm deep", price=1500, sold=False, images=[],
      desc="Ritual captures a quiet afternoon shared over tea between a man and his muse. Surrounded by flowers, food, and a richly patterned rug, the painting explores the beauty of simple rituals and the intimacy found in sharing an ordinary moment with someone who inspires you."),
 dict(name="The Flower Muse", medium="Acrylic on canvas", size="50 × 60 cm", price=4000, sold=False, images=[],
      desc="A quiet gesture of affection: a man offering a pink flower to his muse."),
 dict(name="Skyliner 34", medium="Acrylic", size="30 × 40 cm", price=0, sold=False, images=[],
      desc="An automotive tribute, painted with a semi-realistic, expressive touch."),
 dict(name="Baba's Mustang", medium="Acrylic", size="30 × 60 cm", price=0, sold=False, images=[],
      desc="Inspired by The Kite Runner, this work reflects on memory, sacrifice, and displacement, portraying Baba's Mustang against Kabul's landscape and kites that evoke a homeland left behind."),
]

def slugify(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "artwork"
def load():
    if DATA.exists(): return json.loads(DATA.read_text("utf-8"))
    ps = [dict(p, slug=slugify(p["name"])) for p in SEED]; DATA.write_text(json.dumps(ps, indent=2, ensure_ascii=False), "utf-8"); return ps
E = html.escape
def money(p):
    if not CFG["show_price"]: return ""
    return f"{CFG['currency']} {p['price']:,}" if p.get("price") else "Price on request"
def wa(text=""): return f"https://wa.me/{CFG['whatsapp']}?text={urllib.parse.quote(text)}"

# ---------------------------------------------------------------- CSS / JS
CSS = r"""
:root{--burg:#330000;--burg2:#4d0707;--paper:#e9dcc3;--grey:#dccdb0;--ink:#2a1414;--mut:#85735a}
*{box-sizing:border-box;margin:0}html{scroll-behavior:smooth}
body{background:var(--paper);color:var(--ink);font:400 .8rem/1.9 'IBM Plex Mono',monospace;overflow-x:hidden}
h1,h2,h3,.ht{font:400 2rem/.95 'Instrument Serif',serif;text-transform:uppercase}
.ht{font-size:clamp(2.8rem,8.5vw,5.6rem)}em{font-style:italic}a{color:inherit;text-decoration:none}
.ar{font-family:'Amiri',serif;direction:rtl;font-size:1.6rem;text-transform:none}
a:focus-visible,button:focus-visible{outline:2px solid var(--burg2);outline-offset:3px}
.wrap{max-width:1000px;margin:auto;padding:0 22px}section{padding:100px 0}.dark{background:var(--burg);color:var(--paper)}.grey{background:var(--grey)}
nav{position:fixed;inset:0 0 auto;z-index:50;background:var(--burg);color:var(--paper);height:46px}
nav .wrap{display:flex;align-items:center;justify-content:space-between;height:46px;max-width:none;padding:0 20px}
.logo{font-size:.75rem;letter-spacing:.08em}.links{display:flex;gap:28px;align-items:center;font-size:.75rem}.links a:hover{opacity:.55}
.burger{display:none;background:none;border:0;color:var(--paper);font-size:1.5rem;cursor:pointer}
.cartb{background:none;border:1px solid rgba(233,220,195,.6);color:inherit;font:inherit;padding:0 12px;cursor:pointer}
.btn{display:inline-block;font:500 .72rem 'IBM Plex Mono',monospace;text-transform:uppercase;letter-spacing:.12em;color:var(--paper);background:var(--burg);border:1px solid var(--burg);padding:14px 28px;margin:8px 6px;cursor:pointer;
box-shadow:0 5px 0 #140000,0 14px 26px rgba(51,0,0,.35);transform:perspective(500px) translateZ(0);transition:.18s}
.btn:hover{transform:perspective(500px) translateY(-3px) rotateX(10deg);box-shadow:0 8px 0 #140000,0 20px 34px rgba(51,0,0,.45),0 0 30px rgba(77,7,7,.5)}
.btn:active{transform:translateY(4px);box-shadow:0 1px 0 #140000}.btn[disabled]{opacity:.5;pointer-events:none}
.btn.red{background:transparent;color:var(--burg);box-shadow:0 5px 0 rgba(51,0,0,.3),0 14px 26px rgba(51,0,0,.15)}
.dark .btn{background:var(--paper);color:var(--burg);border-color:var(--paper);box-shadow:0 5px 0 #9a8c72,0 14px 26px rgba(0,0,0,.45),0 0 26px rgba(233,220,195,.12)}
.dark .btn.red{background:transparent;color:var(--paper);box-shadow:0 5px 0 #140000,0 14px 26px rgba(0,0,0,.45)}
.hero{min-height:100vh;padding:86px 20px 50px;display:flex;flex-direction:column;align-items:center;justify-content:space-between;text-align:center}
.mid{position:relative;width:100%;max-width:880px;display:flex;justify-content:center;margin:30px 0}
.fr{width:min(300px,64vw);aspect-ratio:6/5;background:#1a0505;display:grid;place-items:center;overflow:hidden;box-shadow:0 0 60px rgba(0,0,0,.5)}
.fr img{width:100%;height:100%;object-fit:cover}.fr .ar{color:var(--paper);font-size:2.2rem}
.sig{font:400 clamp(6rem,24vw,14rem)/1 'Mrs Saint Delafield',cursive;color:var(--paper);transform:rotate(-5deg);text-shadow:0 0 40px rgba(233,220,195,.25);padding:10px 0}.sigs{font:400 2.4rem/1 'Mrs Saint Delafield',cursive}
.cap{position:absolute;max-width:190px;text-align:left;font-size:.7rem;line-height:1.6}.cap.l{left:4%;bottom:0}.cap.r{right:4%;top:0}
.lab{text-align:center;margin-bottom:60px;font-size:.72rem}.lab i{display:block;font-style:normal}
.num{max-width:540px;margin:auto;position:relative}.n{display:grid;grid-template-columns:44px 1fr;margin-bottom:34px}.n span:first-child{color:#9a8a72}
.script{position:absolute;left:50%;top:48%;transform:translateX(-50%) rotate(-5deg);white-space:nowrap;pointer-events:none;font:400 clamp(4.5rem,17vw,10rem)/1 'Mrs Saint Delafield',cursive;color:var(--burg)}
.pills{text-align:center;margin-top:70px}.pill{display:inline-block;border:1px solid var(--burg);padding:0 14px;margin:4px;font-size:.72rem}
section.tight{padding-bottom:0}.grid{align-items:start;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;padding:0 10px}
.card{display:block;transform-style:preserve-3d;transition:transform .15s;padding-bottom:40px}
.arch{overflow:hidden;background:linear-gradient(160deg,#330000,#140202)}.card:hover .arch{box-shadow:0 18px 40px rgba(51,0,0,.35)}
.card img{width:100%;height:auto;display:block}.ph{aspect-ratio:4/5;width:100%;display:grid;place-items:center;font-size:2.4rem;color:rgba(233,220,195,.35)}
.card h3{font-size:1.9rem;margin:8px 0 2px}.card span{color:var(--mut);font-size:.72rem}.tag{color:var(--burg2)!important}
.contact{text-align:center}.contact p{margin-top:26px}footer{text-align:center;padding:36px 0;font-size:.7rem}
.pp{padding-top:120px}.two{display:grid;grid-template-columns:1fr 1fr;gap:50px;align-items:start}.main{max-width:520px;margin:auto}.main img{width:100%;height:auto;display:block}
.thumbs{display:flex;gap:10px;justify-content:center;margin-top:14px}.thumbs img{width:60px;height:60px;object-fit:cover;cursor:pointer;border:1px solid var(--burg)}
.pp h1{font-size:clamp(2.4rem,6vw,3.6rem);margin:14px 0}.meta{color:var(--mut)}.price{font:400 1.8rem 'Instrument Serif',serif;margin:14px 0 22px}
#dr{position:fixed;top:0;right:0;height:100%;width:min(390px,100%);z-index:90;background:var(--paper);color:var(--ink);border-left:1px solid var(--burg);padding:24px;transform:translateX(105%);transition:.35s;box-shadow:-20px 0 60px rgba(0,0,0,.35);overflow:auto}
#dr.open{transform:none}#dr h3{margin-bottom:16px}#dr .cartb{border-color:var(--burg);color:var(--burg)}.it{display:flex;justify-content:space-between;gap:10px;padding:10px 0;border-bottom:1px solid rgba(51,0,0,.2)}
.it button{background:none;border:0;color:var(--burg);cursor:pointer;font-size:1.1rem}.tot{margin:18px 0}
.rv{opacity:0;transform:translateY(24px);transition:1s}.rv.in{opacity:1;transform:none}
@media(max-width:760px){.burger{display:block}.links{position:absolute;top:46px;left:0;right:0;flex-direction:column;background:var(--burg);padding:20px 0;display:none}.links.open{display:flex}
.two{grid-template-columns:1fr;gap:30px}section{padding:70px 0}.mid{flex-direction:column;align-items:center}.cap{position:static;text-align:center;max-width:none;margin-top:14px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}.rv{opacity:1;transform:none}}
"""
JS = r"""
const K='mb_cart',B=document.body.dataset;let cart=[];try{cart=JSON.parse(localStorage.getItem(K)||'[]')}catch(e){}
const save=()=>{try{localStorage.setItem(K,JSON.stringify(cart))}catch(e){}draw()},$=s=>document.querySelector(s);
document.body.insertAdjacentHTML('beforeend','<aside id="dr" aria-label="Cart"><h3>Your cart <button class="cartb" onclick="dr.classList.remove(\'open\')" style="float:right">close</button></h3><div id="items"></div><div class="tot" id="tot"></div><a id="chk" class="btn red" target="_blank" rel="noopener">Order on WhatsApp</a></aside>');
function draw(){$('#cc').textContent=cart.length;
$('#items').innerHTML=cart.length?cart.map((c,i)=>`<div class="it"><span>${c.n}${B.sp=='1'?'<br><small>'+(c.p?B.cur+' '+c.p.toLocaleString():'Price on request')+'</small>':''}</span><button onclick="cart.splice(${i},1);save()" aria-label="Remove">✕</button></div>`).join(''):'<p>Your cart is empty.</p>';
const t=cart.reduce((a,c)=>a+c.p,0);$('#tot').textContent=cart.length&&B.sp=='1'&&t?'Total: '+B.cur+' '+t.toLocaleString():'';
const m="Hello MUSE BOX! I'd like to order:\n"+cart.map(c=>'- '+c.n+(B.sp=='1'&&c.p?' ('+B.cur+' '+c.p+')':'')).join('\n')+(B.sp=='1'&&t?'\nTotal: '+B.cur+' '+t:'')+'\n\nMy name & delivery address: ';
$('#chk').href='https://wa.me/'+B.wa+'?text='+encodeURIComponent(m);$('#chk').style.display=cart.length?'inline-block':'none'}
function add(b){if(!cart.some(c=>c.s==b.dataset.s))cart.push({s:b.dataset.s,n:b.dataset.n,p:+b.dataset.p});save();dr.classList.add('open')}
document.querySelectorAll('.cartb.o').forEach(b=>b.onclick=()=>dr.classList.add('open'));draw();
document.querySelectorAll('.card').forEach(c=>{c.addEventListener('mousemove',e=>{const r=c.getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;c.style.transform=`perspective(800px) rotateY(${x*12}deg) rotateX(${-y*12}deg) translateZ(6px)`});c.addEventListener('mouseleave',()=>c.style.transform='')});
const io=new IntersectionObserver(es=>es.forEach(e=>e.isIntersecting&&e.target.classList.add('in')),{threshold:.12});document.querySelectorAll('.rv').forEach(e=>io.observe(e));
document.querySelectorAll('.links a').forEach(a=>a.addEventListener('click',()=>$('.links').classList.remove('open')));
"""

# ---------------------------------------------------------------- HTML
def page(title, body, base="", desc=""):
    c = CFG
    nav = "".join(f'<a href="{base}index.html#{h}">{t}</a>' for h, t in
                  [("about", "About"), ("collection", "Collection"), ("shipping", "Shipping"), ("contact", "Contact")])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc or c['tagline'])}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=IBM+Plex+Mono:wght@400;500&family=Mrs+Saint+Delafield&family=Amiri:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{base}assets/style.css"></head>
<body data-wa="{c['whatsapp']}" data-cur="{c['currency']}" data-sp="{1 if c['show_price'] else 0}">
<nav><div class="wrap"><a class="logo" href="{base}index.html">✦ {c['brand']}</a>
<div class="links" id="lk">{nav}<button class="cartb o">Cart <b id="cc">0</b></button></div>
<button class="burger" onclick="lk.classList.toggle('open')" aria-label="Menu">☰</button></div></nav>
{body}
<footer class="dark"><span class="sigs">Muse Box</span><br>© {c['brand']} · {c['artist']} · {c['city']}</footer><script src="{base}assets/app.js"></script></body></html>"""

def thumb(p, base):
    return (f'<img src="{base}images/{E(p["images"][0])}" alt="{E(p["name"])}" loading="lazy">' if p.get("images")
            else '<div class="ph">✦</div>')

def build():
    ps, c = load(), CFG
    for d in ("assets", "product", "images"): (ROOT / d).mkdir(exist_ok=True)
    (ROOT / "assets/style.css").write_text(CSS, "utf-8"); (ROOT / "assets/app.js").write_text(JS, "utf-8"); (ROOT / ".nojekyll").write_text("")
    cards = "".join(f'<a class="card rv" href="product/{p["slug"]}.html"><div class="arch">{thumb(p, "")}</div><h3>{E(p["name"])}</h3>'
                    f'<span>{E(p["size"])}</span><br><span class="{"tag" if p.get("sold") else ""}">{"Sold" if p.get("sold") else money(p)}</span></a>' for p in ps)
    insp = "".join(f'<span class="pill">{E(i)}</span>' for i in c["inspirations"])
    ship = "".join(f'<div class="box"><h3>{E(a)}</h3><p>{E(b)}</p></div>' for a, b in c["shipping"])
    about = "".join(f"<p>{E(t)}</p>" for t in c["about"])
    frame = '<div class="sig">Muse Box</div>'
    num = lambda items: "".join(f'<p class="n"><span>({i:02d})</span><span>{t}</span></p>' for i, t in enumerate(items, 1))
    about = num([E(t) for t in c["about"]])
    ship = num([f"<b>{E(a)}.</b> {E(b)}" for a, b in c["shipping"]])
    body = f"""<header class="hero dark"><h1 class="ht rv">Paintings, <em>that</em></h1>
<div class="mid">{frame}<p class="cap l">Original semi-realistic<br>paintings in acrylic</p><p class="cap r">Handmade by {E(c['artist'])}<br>{E(c['city'])}</p></div>
<div class="rv"><p class="ht"><em>tell</em> a story</p><div style="margin-top:30px"><a class="btn" href="#collection">View collection</a><a class="btn red" href="{wa('Hello MUSE BOX!')}" target="_blank" rel="noopener">Order on WhatsApp</a></div></div></header>
<section id="about"><div class="wrap"><div class="lab">✦<i>About the artist</i></div><div class="num rv">{about}<div class="script">Muse Box</div></div><div class="pills rv">{insp}</div></div></section>
<section id="collection" class="tight"><div class="wrap"><div class="lab">✦<i>The collection</i></div></div><div class="grid">{cards}</div></section>
<section id="shipping" class="grey"><div class="wrap"><div class="lab">✦<i>Shipping &amp; delivery</i></div><div class="num rv">{ship}<div class="script" style="top:35%">delivery</div></div></div></section>
<section id="contact" class="dark"><div class="wrap contact rv"><div class="lab">✦<i>Contact</i></div><h2 class="ht">Say <em>hello</em></h2><p>
<a class="btn" href="{wa('Hello MUSE BOX!')}" target="_blank" rel="noopener">WhatsApp</a>
<a class="btn red" href="https://instagram.com/{c['instagram']}" target="_blank" rel="noopener">Instagram @{c['instagram']}</a>
<a class="btn red" href="https://tiktok.com/@{c['tiktok']}" target="_blank" rel="noopener">TikTok @{c['tiktok']}</a></p>
<p>{c['city']}{(' · <a href="mailto:' + c['email'] + '">' + c['email'] + '</a>') if c['email'] else ''}</p></div></section>"""
    (ROOT / "index.html").write_text(page(f"{c['brand']} · {c['artist']}", body), "utf-8")
    for p in ps:
        imgs = p.get("images") or []
        main = f'<img id="mi" src="../images/{E(imgs[0])}" alt="{E(p["name"])}" style="width:100%;height:auto;display:block">' if imgs else '<div class="ph">✦</div>'
        th = "".join(f'<img src="../images/{E(i)}" alt="" onclick="mi.src=this.src">' for i in imgs) if len(imgs) > 1 else ""
        buy = ('<p class="tag">This artwork has found its home.</p>' if p.get("sold") else
               f'<button class="btn" data-s="{p["slug"]}" data-n="{E(p["name"])}" data-p="{(p.get("price") or 0) if CFG["show_price"] else 0}" onclick="add(this)">Add to cart</button> '
               f'<a class="btn red" target="_blank" rel="noopener" href="{wa(f"Hello MUSE BOX! I would like to order {p["name"]} ({p["size"]}).")}">Order on WhatsApp</a>')
        b = f"""<section class="pp"><div class="wrap two"><div><div class="arch main">{main}</div><div class="thumbs">{th}</div></div>
<div><a href="../index.html#collection">← Collection</a><h1>{E(p['name'])}</h1><div class="meta">{E(p.get('medium',''))}</div><div class="meta">{E(p['size'])}</div>
{('<div class="price">' + ("Sold" if p.get("sold") else money(p)) + '</div>') if (p.get("sold") or money(p)) else '<div style="height:18px"></div>'}<p style="margin-bottom:28px">{E(p['desc'])}</p>{buy}
<p class="meta" style="margin-top:26px">Original, one of a kind. See <a href="../index.html#shipping">shipping</a>.</p></div></div></section>"""
        (ROOT / f"product/{p['slug']}.html").write_text(page(f"{p['name']} · {c['brand']}", b, "../", p["desc"][:150]), "utf-8")
    print(f"Built {len(ps)} products. Open index.html to preview.")

# ---------------------------------------------------------------- ADMIN
ADMIN = r"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>MUSE BOX admin</title>
<style>body{background:#0a0405;color:#efe3d0;font:16px system-ui;max-width:820px;margin:auto;padding:20px}h1{color:#f0d58a}
.c{border:1px solid #cfa84e55;background:#14070a;border-radius:12px;padding:16px;margin:16px 0;display:grid;gap:8px}
input,textarea{background:#0a0405;color:#efe3d0;border:1px solid #cfa84e88;border-radius:8px;padding:9px;font:inherit;width:100%}
button{background:#cfa84e;border:0;border-radius:8px;padding:11px 18px;font-weight:700;cursor:pointer;margin:4px}button.r{background:#8f1224;color:#fff}
img{width:70px;height:70px;object-fit:cover;border-radius:8px;margin:3px}.t{position:sticky;bottom:0;background:#0a0405;padding:10px 0}#m{white-space:pre-wrap;color:#f0d58a}</style>
<h1>✦ MUSE BOX admin</h1><div id=L></div><div class=t><button onclick=add()>+ Add painting</button><button onclick=go(0)>Save &amp; rebuild</button>
<button class=r onclick=go(1)>Save &amp; publish to GitHub</button><div id=m></div></div>
<script>
let P=[];const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;');
fetch('/api/products').then(r=>r.json()).then(d=>{P=d;draw()});
function add(){P.push({name:'New painting',medium:'Acrylic on canvas',size:'',price:0,desc:'',images:[],sold:false});draw()}
function draw(){L.innerHTML=P.map((p,i)=>`<div class=c><b>${esc(p.name)}</b>
<input placeholder=Name value="${esc(p.name)}" oninput="P[${i}].name=this.value"><input placeholder="Medium" value="${esc(p.medium)}" oninput="P[${i}].medium=this.value">
<input placeholder="Size e.g. 50 × 60 cm" value="${esc(p.size)}" oninput="P[${i}].size=this.value"><input type=number placeholder="Price (0 = on request)" value="${p.price||0}" oninput="P[${i}].price=+this.value">
<textarea rows=4 placeholder=Description oninput="P[${i}].desc=this.value">${esc(p.desc)}</textarea>
<div>${p.images.map((m,j)=>`<span><img src="${m.data||'/images/'+m}"><a href=# onclick="P[${i}].images.splice(${j},1);draw();return false">✕</a></span>`).join('')}</div>
<input type=file accept="image/*" multiple onchange="pick(${i},this)"><label><input type=checkbox style="width:auto" ${p.sold?'checked':''} onchange="P[${i}].sold=this.checked"> Sold</label>
<button class=r onclick="if(confirm('Delete?')){P.splice(${i},1);draw()}">Delete painting</button></div>`).join('')}
function pick(i,el){[...el.files].forEach(f=>{const r=new FileReader();r.onload=()=>{P[i].images.push({name:f.name,data:r.result});draw()};r.readAsDataURL(f)})}
function go(pub){m.textContent='Working...';fetch('/api/save',{method:'POST',body:JSON.stringify({products:P,publish:pub})}).then(r=>r.json()).then(d=>{P=d.products;draw();m.textContent=d.msg})}
</script>"""

class Admin(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, ct="text/html; charset=utf-8"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/api/products"): self.send(json.dumps(load()), "application/json")
        elif self.path.startswith("/images/") and (IMG / Path(self.path).name).is_file(): self.send((IMG / Path(self.path).name).read_bytes(), "image/jpeg")
        else: self.send(ADMIN)
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        IMG.mkdir(exist_ok=True); out, used = [], set()
        for p in d["products"]:
            base = slugify(p["name"]); s, n = base, 2
            while s in used: s, n = f"{base}-{n}", n + 1
            used.add(s); p["slug"] = s; names = []
            for k, m in enumerate(p["images"]):
                if isinstance(m, dict):
                    ext = Path(m["name"]).suffix.lower() or ".jpg"; fn = f"{s}-{len(list(IMG.glob(s + '-*')))+1}{ext}"
                    (IMG / fn).write_bytes(base64.b64decode(m["data"].split(",", 1)[1])); m = fn
                names.append(m)
            p["images"] = names; out.append(p)
        DATA.write_text(json.dumps(out, indent=2, ensure_ascii=False), "utf-8"); build(); msg = "Saved and site rebuilt ✔"
        if d.get("publish"):
            try:
                git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
                git("add", "-A"); r1 = git("commit", "-m", "Update artworks"); r2 = git("push")
                msg += "\n" + ("Published to GitHub ✔ (live in ~1 minute)" if r2.returncode == 0 else "Git push failed:\n" + r2.stderr + r1.stdout)
            except FileNotFoundError: msg += "\nGit is not installed."
        self.send(json.dumps(dict(products=out, msg=msg)), "application/json")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "admin":
        build(); print("Admin running at http://127.0.0.1:8000  (Ctrl+C to stop)")
        webbrowser.open("http://127.0.0.1:8000"); ThreadingHTTPServer(("127.0.0.1", 8000), Admin).serve_forever()
    else: build()

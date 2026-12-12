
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

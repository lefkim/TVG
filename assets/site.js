const panel=document.getElementById('panel'),burger=document.getElementById('burger');
if(burger)burger.onclick=()=>{panel.classList.toggle('open');burger.classList.toggle('x')};
document.querySelectorAll('.g-item').forEach(it=>it.addEventListener('click',e=>{
  if(e.target.closest('.mapbtn')){e.preventDefault();return;}
  it.classList.toggle('open');
}));
function lang(l){
  const t=document.getElementById('logoTxt');
  if(t){t.textContent=l==='en'?'TVG':'테오화랑';t.className='txt'+(l==='en'?' en':'');}
  document.querySelectorAll('.panel a[data-ko]').forEach(a=>{
    a.innerHTML = l==='en' ? a.dataset.en : a.dataset.ko+' <em>'+a.dataset.en+'</em>';});
  document.getElementById('ko').classList.toggle('on',l==='ko');
  document.getElementById('en').classList.toggle('on',l==='en');
  document.documentElement.lang=l; try{localStorage.setItem('tvg-lang',l)}catch(e){}
}
const ko=document.getElementById('ko'),en=document.getElementById('en');
function go(l){const a=document.querySelector('link[rel=alternate][hreflang='+l+']');if(a&&a.href!==location.href.split('#')[0]){try{localStorage.setItem('tvg-lang',l)}catch(e){}location.href=a.href;return true}return false}
if(ko){ko.onclick=()=>{if(!go('ko'))lang('ko')};en.onclick=()=>{if(!go('en'))lang('en')};}

/* 작품 뷰어: 한 점씩 크게 + 썸네일 줄 */
(function(){
  const pad=n=>String(n).padStart(2,'0');
  document.querySelectorAll('.works[data-viewer]').forEach(works=>{
    const ko=document.documentElement.lang!=='en';
    const items=[...works.querySelectorAll('.work')].map(w=>{const wim=w.querySelector('.wim'),img=wim&&wim.querySelector('img');
      return wim&&{wim,src:img.getAttribute('src'),srcset:img.getAttribute('srcset')||'',cap:w.querySelector('.cap').innerHTML.replace(/<br>$/,''),note:(w.querySelector('.wnote')||{}).innerHTML||'',sc:w.dataset.scale||''}}).filter(Boolean);
    const N=items.length; if(N<2) return;
    const v=document.createElement('div'); v.className='wv';
    v.innerHTML='<div class="wv-stage"><div class="wv-fig"><img alt=""></div><div class="wv-cap" aria-live="polite"></div>'
      +'<button class="wv-arw p" aria-label="'+(ko?'이전 작품':'Previous')+'">&#8592;</button><button class="wv-arw n" aria-label="'+(ko?'다음 작품':'Next')+'">&#8594;</button></div><div class="wv-strip"></div><div class="wv-note"></div>';
    const fig=v.querySelector('.wv-fig'),im=fig.querySelector('img'),cap=v.querySelector('.wv-cap'),strip=v.querySelector('.wv-strip'),note=v.querySelector('.wv-note');
    let cur=0;
    items.forEach((it,k)=>{const b=document.createElement('button');b.className='wv-th';b.setAttribute('aria-label',(ko?'작품 ':'Work ')+(k+1));
      const t=it.srcset.split(',')[0].trim().split(' ')[0]||it.src;
      b.innerHTML='<img loading="lazy" alt="" src="'+t+'">';b.onclick=()=>show(k);strip.appendChild(b);it.th=b;});
    function show(k,first){cur=(k+N)%N;const it=items[cur];
      const set=()=>{im.srcset=it.srcset;im.sizes='(min-width:1000px) 60vw, 92vw';im.src=it.src;im.alt=it.wim.querySelector('img').alt;im.style.transform=it.sc?'scale('+it.sc+')':'';};
      if(first) set(); else {im.classList.add('fade');setTimeout(()=>{im.onload=()=>im.classList.remove('fade');set();},140);}
      cap.innerHTML=(it.cap||'<span class="none">'+(ko?'작품 정보 준비 중':'Details to come')+'</span>')+'<div class="wv-n">'+pad(cur+1)+' / '+pad(N)+'</div>';
      if(note.dataset.k!==it.note){note.dataset.k=it.note;note.innerHTML=it.note?'<p>'+it.note+'</p>':'';}
      items.forEach((x,i)=>x.th.classList.toggle('on',i===cur));
      if(!first){const s=strip,b=it.th;if(b.offsetLeft<s.scrollLeft||b.offsetLeft+b.offsetWidth>s.scrollLeft+s.clientWidth)s.scrollTo({left:b.offsetLeft-s.clientWidth/2,behavior:'smooth'});}}
    v.querySelector('.p').onclick=()=>show(cur-1); v.querySelector('.n').onclick=()=>show(cur+1);
    fig.onclick=()=>items[cur].wim.click();
    let sx=null; fig.addEventListener('touchstart',e=>sx=e.touches[0].clientX,{passive:true});
    fig.addEventListener('touchend',e=>{if(sx===null)return;const d=e.changedTouches[0].clientX-sx;sx=null;if(Math.abs(d)>40){e.preventDefault();show(cur+(d<0?1:-1));}});
    const hold=document.createElement('div'); hold.hidden=true; items.forEach(it=>hold.appendChild(it.wim));
    works.replaceWith(v); v.after(hold); show(0,true);
  });
})();

/* 이미지 확대 보기 */
(function(){
  const zs=[...document.querySelectorAll('.zoomable')];
  if(!zs.length) return;
  const lb=document.createElement('div'); lb.id='lb'; lb.tabIndex=-1;
  lb.innerHTML='<button class="cl" aria-label="닫기">&times;</button>'
    +'<button class="pv" aria-label="이전">&#8249;</button>'
    +'<button class="nx" aria-label="다음">&#8250;</button>'
    +'<img alt=""><div class="cap"></div>';
  document.body.appendChild(lb);
  const im=lb.querySelector('img'), cap=lb.querySelector('.cap');
  let i=0;
  function show(n){
    i=(n+zs.length)%zs.length; const el=zs[i];
    lb.classList.remove('rdy');
    im.onload=()=>lb.classList.add('rdy');
    im.src=el.dataset.full; im.alt=el.dataset.cap||'';
    cap.innerHTML=(el.dataset.cap?'<b>'+el.dataset.cap+'</b>':'')+(el.dataset.sub?'<span class="sub">'+el.dataset.sub+'</span>':'')
      +(zs.length>1?'  '+(i+1)+' / '+zs.length:'');
    lb.querySelector('.pv').style.display=lb.querySelector('.nx').style.display=
      zs.length>1?'block':'none';
  }
  function open(n){ show(n); lb.classList.add('on');
    document.body.style.overflow='hidden'; lb.focus(); }
  function close(){ lb.classList.remove('on','rdy'); im.src='';
    document.body.style.overflow=''; }
  zs.forEach((el,n)=>el.addEventListener('click',()=>open(n)));
  lb.addEventListener('click',e=>{
    if(e.target.classList.contains('pv')) return show(i-1);
    if(e.target.classList.contains('nx')) return show(i+1);
    if(e.target===im) return show(i+1);
    close();
  });
  document.addEventListener('keydown',e=>{
    if(!lb.classList.contains('on')) return;
    if(e.key==='Escape') close();
    else if(e.key==='ArrowLeft') show(i-1);
    else if(e.key==='ArrowRight') show(i+1);
  });
})();

/* exhibition booklet: page-turn viewer */
(function(){
  var books=document.querySelectorAll('.book[data-book]');
  if(!books.length) return;
  var s=document.createElement('script'); s.src='/assets/page-flip.js'; s.onload=function(){books.forEach(init)}; document.head.appendChild(s);
  function prep(raw,narrow){
    var d=JSON.parse(raw);
    if(narrow){d.pages=d.pages.filter(function(_,i){return d.blank.indexOf(i)<0}); d.hard=[0,d.pages.length-1]; d.blank=[]; d.off=0; d.total=0;}
    else d.off=('off' in d)?d.off:1;
    return d;
  }
  function build(stage,d,pw,ph,num,el,L){
    var host=document.createElement('div'); host.className='book-flip';
    d.pages.forEach(function(src,i){
      var p=document.createElement('div'); p.className='bk-pg'+(d.blank.indexOf(i)>=0?' blank':'');
      if(d.hard.indexOf(i)>=0) p.setAttribute('data-density','hard');
      if(d.blank.indexOf(i)<0){var im=document.createElement('img'); im.src=src; im.alt=''; im.loading=i<4?'eager':'lazy'; im.draggable=false; p.appendChild(im);}
      host.appendChild(p);
    });
    stage.innerHTML=''; stage.appendChild(host);
    var pf=new St.PageFlip(host,{width:pw,height:ph,size:'stretch',minWidth:200,maxWidth:pw,minHeight:120,maxHeight:ph,
      showCover:true,usePortrait:true,maxShadowOpacity:.35,mobileScrollSupport:true,flippingTime:800,drawShadow:true,autoSize:true});
    pf.loadFromHTML(host.querySelectorAll('.bk-pg'));
    var N=d.pages.length;
    function pn(k){return k===0?L[0]:k===N-1?L[1]:d.blank.indexOf(k)>=0?null:String(k-d.off)}
    function upd(){var i=pf.getCurrentPageIndex(), land=pf.getOrientation()==='landscape';
      var ks=(land&&i>0&&i<N-1)?[i,i+1]:[i];
      var t=ks.map(pn).filter(function(x){return x!=null});
      num.textContent=t.join('–')+(t[0]===L[0]||t[0]===L[1]?'':' / '+(d.total||(N-2-2*d.off)));
      el.classList.toggle('at-start',i===0); el.classList.toggle('at-end',ks[ks.length-1]>=N-1);}
    pf.on('flip',upd); pf.on('changeOrientation',upd); upd();
    return pf;
  }
  function init(el){
    var raw=el.getAttribute('data-book');
    var stage=el.querySelector('.book-stage'), num=el.querySelector('.bk-num');
    var L=(el.getAttribute('data-l')||'Cover|Back').split('|');
    var d=prep(raw,stage.clientWidth<560);
    var pf=build(stage,d,d.w/2,d.h/2,num,el,L);
    var cur=function(){return d.pages[pf.getCurrentPageIndex()]};
    el.querySelector('.bk-prev').onclick=function(){pf.flipPrev()};
    el.querySelector('.bk-next').onclick=function(){pf.flipNext()};
    el.addEventListener('keydown',function(e){if(e.key==='ArrowLeft')pf.flipPrev(); if(e.key==='ArrowRight')pf.flipNext();});
    el.tabIndex=0;
    var big=el.querySelector('.bk-big'); if(!big) return;
    big.onclick=function(){
      var vw=window.innerWidth, vh=window.innerHeight, narrow=vw<700;
      var bd=prep(raw,narrow);
      var ph=Math.min(bd.h, vh-(narrow?120:110)), pw=ph*bd.w/bd.h;
      var maxW=narrow?vw-24:(vw-48)/2; if(pw>maxW){pw=maxW; ph=pw*bd.h/bd.w;}
      var ov=document.createElement('div'); ov.className='book-ov'; ov.setAttribute('role','dialog'); ov.setAttribute('aria-modal','true');
      ov.innerHTML='<button type="button" class="bk-x" aria-label="close">×</button><div class="book-stage"></div>'
        +'<div class="book-ctl"><button type="button" class="bk-prev" aria-label="prev">←</button><span class="bk-num"></span><button type="button" class="bk-next" aria-label="next">→</button></div>';
      document.body.appendChild(ov); document.documentElement.style.overflow='hidden';
      var st=ov.querySelector('.book-stage'); st.style.maxWidth=(narrow?pw:pw*2)+'px';
      var p2=build(st,bd,Math.floor(pw),Math.floor(ph),ov.querySelector('.bk-num'),ov,L);
      var at=bd.pages.indexOf(cur()); if(at>0) p2.turnToPage(at);
      ov.querySelector('.bk-prev').onclick=function(){p2.flipPrev()};
      ov.querySelector('.bk-next').onclick=function(){p2.flipNext()};
      function key(e){if(e.key==='Escape')close(); if(e.key==='ArrowLeft')p2.flipPrev(); if(e.key==='ArrowRight')p2.flipNext();}
      function close(){var to=d.pages.indexOf(bd.pages[p2.getCurrentPageIndex()]); try{p2.destroy()}catch(_){}
        ov.remove(); document.documentElement.style.overflow=''; document.removeEventListener('keydown',key);
        if(to>=0) pf.turnToPage(to); el.focus();}
      ov.querySelector('.bk-x').onclick=close;
      ov.addEventListener('click',function(e){if(e.target===ov)close();});
      document.addEventListener('keydown',key);
    };
  }
})();

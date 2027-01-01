/* Pátio esquemático: geometria 3D e câmera próprias, sem bibliotecas externas. */
(() => {
  'use strict';
  const DOCKS = Array.from({length:8},(_,i)=>({id:'D'+String(i+1).padStart(2,'0'),x:-42+i*12,z:12}));
  const COLORS={livre:'#77aeb8',agendado:'#e8b557',em_descarga:'#55cda7'};
  const LABEL={livre:'Sem agendamento ativo',agendado:'Agendado hoje',em_descarga:'Em descarga'};
  let host=null,canvas=null,ctx=null,observer=null,rows=[],selected='D01',yaw=.60,pitch=.55,distance=175,drag=null,pending=0,active=false,markers=[];
  const state=new Map();
  const dateLocal=()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')};
  const clean=v=>String(v??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase();
  function normalizeDock(v){const m=clean(v).match(/^(?:d|doca)\s*[-_]?\s*0?([1-8])$/);return m?'D'+m[1].padStart(2,'0'):null;}
  function stage(v){return clean(v).replace(/\s+/g,'_');}
  function collect(input,today=dateLocal()){
    const mapped=new Map(DOCKS.map(d=>[d.id,[]])),unknown=[];
    for(const r of Array.isArray(input)?input:[]){
      if(!r || String(r.data??'').slice(0,10)!==today)continue;
      if(!['agendado','em_descarga'].includes(stage(r.status)))continue;
      const id=normalizeDock(r.doca);
      if(id)mapped.get(id).push(r);else unknown.push(r);
    }
    return {mapped,unknown};
  }
  function status(id){const rs=state.get(id)||[];return rs.some(r=>stage(r.status)==='em_descarga')?'em_descarga':rs.length?'agendado':'livre';}
  const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e;};
  function button(text,title,action){const b=el('button','fs-control',text);b.type='button';b.title=title;b.setAttribute('aria-label',title);b.addEventListener('click',action);return b;}
  function choose(id){selected=id;refresh();requestDraw();}
  function refresh(){
    if(!host)return;
    for(const d of DOCKS){
      const b=host.querySelector('[data-dock="'+d.id+'"]');if(!b)continue;
      const v=status(d.id);b.dataset.state=v;b.setAttribute('aria-pressed',String(selected===d.id));b.title=d.id+' · '+LABEL[v];b.querySelector('span').textContent=(state.get(d.id)||[]).length||'–';
    }
    const info=host.querySelector('.fs-detail');info.replaceChildren();
    const s=status(selected),h=el('div','fs-detail-head');h.append(el('strong','',selected),el('span','fs-badge',LABEL[s]));h.lastChild.dataset.state=s;info.append(h);
    const list=state.get(selected)||[];
    if(!list.length)info.append(el('p','fs-empty','Nenhuma descarga ou reserva ativa para esta doca hoje.'));
    else list.forEach(r=>{const div=el('div','fs-job');div.append(el('b','',String(r.transportadora||'Transportadora não informada')),el('span','',String(r.placa||'Placa não informada')+' • '+String(r.inicio||'–').slice(0,5)+'–'+String(r.fim||'–').slice(0,5)));info.append(div);});
    const count=DOCKS.filter(d=>status(d.id)==='em_descarga').length;
    const reserved=DOCKS.filter(d=>status(d.id)==='agendado').length;
    host.querySelector('.fs-stat-active').textContent=count+' em descarga';
    host.querySelector('.fs-stat-reserved').textContent=reserved+' agendadas';
    const unknown=host.querySelector('.fs-unmapped');unknown.textContent='';
    const extras=collect(rows).unknown;
    if(extras.length){unknown.textContent=extras.length+' registro(s) sem doca mapeada (D01–D08): '+[...new Set(extras.map(r=>String(r.doca||'não informada')))].join(', ');}
  }
  function update(input){rows=Array.isArray(input)?input.slice():[];const c=collect(rows);state.clear();for(const [k,v] of c.mapped)state.set(k,v);refresh();requestDraw();}
  // O renderizador projeta vértices de uma malha tridimensional em perspectiva.
  function draw(){
    pending=0;if(!canvas||!ctx||!host?.isConnected)return;
    const r=canvas.getBoundingClientRect();if(r.width<1||r.height<1)return;
    const dpr=Math.min(window.devicePixelRatio||1,2),w=r.width,h=r.height;
    if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);}
    ctx.setTransform(dpr,0,0,dpr,0,0);
    const sky=ctx.createLinearGradient(0,0,0,h);sky.addColorStop(0,'#e7f0f4');sky.addColorStop(1,'#b9cbd4');ctx.fillStyle=sky;ctx.fillRect(0,0,w,h);
    const sy=Math.sin(yaw),cy=Math.cos(yaw),sp=Math.sin(pitch),cp=Math.cos(pitch);
    const focal=Math.min(w,h)*1.32,depth=p=>distance-p[0]*sy*cp-p[1]*sp-p[2]*cy*cp;
    const proj=p=>{const z=depth(p);return {x:w*.5+(p[0]*cy-p[2]*sy)*focal/z,y:h*.49-(-p[0]*sy*sp+p[1]*cp-p[2]*cy*sp)*focal/z,z};};
    const faces=[];
    function poly(pts,color,outline=null){const pp=pts.map(proj);if(pp.some(p=>p.z<=4))return;faces.push({pp,color,outline,z:pp.reduce((a,p)=>a+p.z,0)/pp.length});}
    function shade(hex,n){const x=parseInt(hex.slice(1),16);return '#'+[x>>16,(x>>8)&255,x&255].map(v=>Math.max(0,Math.min(255,Math.round(v*n))).toString(16).padStart(2,'0')).join('');}
    function box(x,y,z,dx,dy,dz,c){
      const X=x+dx,Y=y+dy,Z=z+dz,vs=[[x,y,z],[X,y,z],[X,y,Z],[x,y,Z],[x,Y,z],[X,Y,z],[X,Y,Z],[x,Y,Z]];
      [[0,1,5,4,.78],[1,2,6,5,.85],[2,3,7,6,.95],[3,0,4,7,.67],[4,5,6,7,1.12]].forEach(([a,b,d,e,k])=>poly([vs[a],vs[b],vs[d],vs[e]],shade(c,k),'rgba(22,52,76,.19)'));
    }
    function rect(x,z,dx,dz,c,y=.05){poly([[x,y,z],[x+dx,y,z],[x+dx,y,z+dz],[x,y,z+dz]],c);}
    function line(x,z,x2,z2,width,c,y=.10){const l=Math.hypot(x2-x,z2-z)||1,ox=(z2-z)/l*width/2,oz=-(x2-x)/l*width/2;poly([[x+ox,y,z+oz],[x2+ox,y,z2+oz],[x2-ox,y,z2-oz],[x-ox,y,z-oz]],c);}
    // Superfície base fica atrás de todos os objetos, mesmo quando a câmera gira.
    const ground=[[-62,-.35,-48],[62,-.35,-48],[62,-.35,48],[-62,-.35,48]].map(proj);
    ctx.beginPath();ground.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));ctx.closePath();ctx.fillStyle='#c6d1d0';ctx.fill();ctx.strokeStyle='#8398a2';ctx.stroke();
    // Pavimento e linhas de circulação.
    rect(-59,-45,118,90,'#aebfc2',-.20);rect(-56,15,112,24,'#9aaeb6',-.14);rect(-56,31,112,10,'#637b89',-.08);rect(50,-40,10,78,'#637b89',-.07);
    line(-53,36,49,36,.32,'#e9e4bc',.12);line(55,-40,55,32,.34,'#e9e4bc',.12);
    for(let x=-51;x<47;x+=8)line(x,34,x+4,34,.17,'#f1f4ee',.13);
    for(const d of DOCKS){rect(d.x-5.4,10,10.8,19,'#bdcacc',.03);line(d.x-5.4,10,d.x-5.4,29,.28,'#f2efd9',.16);line(d.x+5.4,10,d.x+5.4,29,.28,'#f2efd9',.16);}
    // O pavimento deve ser concluído antes de ordenar as faces dos volumes;
    // uma única face grande do chão não pode ocultar o galpão.
    function paintFaces(){
      faces.sort((a,b)=>b.z-a.z);
      for(const f of faces){ctx.beginPath();f.pp.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));ctx.closePath();ctx.fillStyle=f.color;ctx.fill();if(f.outline){ctx.strokeStyle=f.outline;ctx.lineWidth=.7;ctx.stroke();}}
      faces.length=0;
    }
    paintFaces();
    // Galpão, fachada, cobertura e lanternins industriais.
    box(-54,0,-39,102,13,49,'#8fa9b9');box(-55,13,-40,104,1.3,51,'#d9e3e5');
    for(let x=-45;x<46;x+=18){box(x,14.3,-28,11,.8,10,'#9fbcca');box(x,14.3,-12,11,.8,10,'#a1bdc9');}
    box(-54,0,10,102,.45,2,'#45657a');box(-54,12,10,102,.65,.8,'#3b627d');
    for(const d of DOCKS){
      box(d.x-4.3,0,10.02,8.6,8.1,1,'#47687a');box(d.x-3.6,.5,11.05,7.2,6.8,.4,'#6e8996');
      for(let y=1;y<7;y+=1.35)box(d.x-3.56,y,11.48,7.12,.13,.10,'#a9c1cc');
      box(d.x-4.4,7.4,11.1,8.8,.46,.65,COLORS[status(d.id)]);
      if(selected===d.id){line(d.x-5.2,12,d.x-5.2,27,.54,'#154c65',.2);line(d.x+5.2,12,d.x+5.2,27,.54,'#154c65',.2);line(d.x-5.2,27,d.x+5.2,27,.54,'#154c65',.2);}
      // O caminhão indica apenas estado em descarga, não localização do veículo.
      if(status(d.id)==='em_descarga'){
        box(d.x-2.9,.55,13.5,5.8,4.8,10.3,'#d7edf0');box(d.x-2.5,.55,23.9,5,3.4,4.0,'#257e94');
        box(d.x-3.15,.1,15,1.0,1.1,2.6,'#304955');box(d.x+2.2,.1,15,1.0,1.1,2.6,'#304955');
      }
    }
    // Portaria, estacionamento e contêineres são elementos da maquete.
    box(48,0,37,9,4.5,8,'#9bb5c0');box(47.5,4.5,36.5,10,.6,9,'#e1e9e8');box(51,1.5,45,4,2,.2,'#486c87');
    rect(-57,-44,15,9,'#8196a0',.1);
    for(let i=0;i<4;i++){rect(-56+i*3.6,-43,3.3,7,'#9eaeb4',.14);line(-56+i*3.6,-43,-56+i*3.6,-36,.2,'#e9eee9',.18);}
    const cont=[[-59,-18,'#ca9058'],[-59,-7,'#789aac'],[-59,4,'#c1a46b']];
    for(const [x,z,c] of cont){box(x,0,z,3.7,3.2,9,c);for(let t=0;t<9;t+=1.4)box(x-.02,0,z+t,.10,3.2,.12,shade(c,.75));}
    // Desenha as faces do fundo para a frente para manter a profundidade visual.
    paintFaces();
    markers=[];
    if(cy>0.10){
      const sorted=DOCKS.map(d=>({d,p:proj([d.x,8.8,12.4])})).sort((a,b)=>b.p.z-a.p.z);
      for(const {d,p} of sorted){const s=status(d.id),sel=d.id===selected;ctx.fillStyle=sel?'#12394e':'#edf4f4';ctx.strokeStyle=sel?'#55cda7':'#557181';ctx.lineWidth=sel?2:1;ctx.beginPath();ctx.roundRect(p.x-15,p.y-10,30,20,4);ctx.fill();ctx.stroke();ctx.fillStyle=sel?'#fff':'#234758';ctx.font='bold 10px Segoe UI, sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(d.id,p.x,p.y);markers.push({id:d.id,x:p.x,y:p.y});ctx.fillStyle=COLORS[s];ctx.beginPath();ctx.arc(p.x+13,p.y-9,3.8,0,Math.PI*2);ctx.fill();}
    }
    ctx.fillStyle='#243d51';ctx.font='600 11px Segoe UI,sans-serif';ctx.textAlign='left';ctx.textBaseline='alphabetic';ctx.fillText('MAQUETE CONCEITUAL',12,h-12);
  }
  function requestDraw(){if(!pending&&active)pending=requestAnimationFrame(draw);}
  function mount(container){
    if(typeof container==='string')container=document.querySelector(container);if(!container)return;
    if(host===container&&canvas?.isConnected){requestDraw();return;}
    observer?.disconnect();host=container;host.classList.add('fs-scene');host.replaceChildren();active=true;
    const intro=el('div','fs-intro');const heading=el('div','');heading.append(el('h2','','Pátio logístico'),el('p','','Visão operacional • geometria ilustrativa, não localização GPS'));intro.append(heading);
    const totals=el('div','fs-totals');totals.append(el('span','fs-stat-active','0 em descarga'),el('span','fs-stat-reserved','0 agendadas'));intro.append(totals);host.append(intro);
    const grid=el('div','fs-grid'),view=el('div','fs-view'),side=el('aside','fs-side');grid.append(view,side);host.append(grid);
    canvas=el('canvas','fs-canvas');canvas.setAttribute('aria-label','Maquete tridimensional do pátio; use os controles para girar ou ampliar');canvas.tabIndex=0;view.append(canvas);ctx=canvas.getContext('2d');
    const toolbar=el('div','fs-toolbar');const orbit=v=>{yaw+=v;requestDraw();},zoom=v=>{distance=Math.max(140,Math.min(300,distance+v));requestDraw();};
    toolbar.append(button('↶','Girar à esquerda',()=>orbit(-.20)),button('↷','Girar à direita',()=>orbit(.20)),button('＋','Aproximar',()=>zoom(-16)),button('−','Afastar',()=>zoom(16)),button('Vista inicial','Restaurar vista inicial',()=>{yaw=.60;pitch=.55;distance=175;requestDraw();}));view.append(toolbar);
    const hint=el('p','fs-hint','Arraste para orbitar • roda do mouse para zoom • clique em uma doca');view.append(hint);
    side.append(el('h3','','Mapa de docas'),el('p','fs-hint','Selecione uma doca para abrir a agenda de hoje.'));
    const map=el('div','fs-map');map.append(el('div','fs-warehouse','GALPÃO DE DESCARGA'));const dockRow=el('div','fs-docks');
    for(const d of DOCKS){const b=el('button','fs-dock');b.type='button';b.dataset.dock=d.id;b.append(el('b','',d.id),el('span','','–'));b.addEventListener('click',()=>choose(d.id));dockRow.append(b);}
    map.append(dockRow,el('div','fs-yard','ÁREA DE MANOBRA'),el('div','fs-lane','➝ Via de circulação'),el('div','fs-gate','Portaria / saída'));side.append(map);
    const legend=el('div','fs-legend');for(const s of Object.keys(LABEL)){const e=el('span','',LABEL[s]);e.dataset.state=s;legend.append(e);}side.append(legend,el('div','fs-detail'),el('p','fs-unmapped'));
    canvas.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY,moved:false};canvas.setPointerCapture(e.pointerId);});
    canvas.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>2)drag.moved=true;yaw-=dx*.007;pitch=Math.max(.22,Math.min(1.25,pitch+dy*.006));drag.x=e.clientX;drag.y=e.clientY;requestDraw();});
    canvas.addEventListener('pointerup',e=>{if(drag&&!drag.moved){const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;const m=markers.slice().reverse().find(a=>Math.hypot(x-a.x,y-a.y)<18);if(m)choose(m.id);}drag=null;});
    canvas.addEventListener('pointercancel',()=>{drag=null;});
    canvas.addEventListener('wheel',e=>{e.preventDefault();zoom(e.deltaY*.08);},{passive:false});
    canvas.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();orbit(e.key==='ArrowLeft'?-.16:.16);}if(e.key==='+'||e.key==='-'){e.preventDefault();zoom(e.key==='+'?-12:12);}});
    if(!ctx){view.append(el('p','fs-hint','O navegador não conseguiu inicializar a maquete. O mapa permanece disponível.'));}
    if(typeof ResizeObserver!=='undefined'){observer=new ResizeObserver(requestDraw);observer.observe(canvas);}
    update(rows);
  }
  window.FilaScene={mount,update,normalizeDock,collect};
})();

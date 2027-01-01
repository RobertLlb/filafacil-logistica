/* Mapa local da operação. Projeção Web Mercator, sem geocodificação ou roteamento externo. */
(() => {
  'use strict';
  const MAX_LAT=85.05112878, T=256, MIN_Z=3, MAX_Z=18;
  const TILE_URL='https://tile.openstreetmap.org/{z}/{x}/{y}.png';
  const E=(tag,cls,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e;};
  const S=(tag,attrs)=>{const e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs||{}))e.setAttribute(k,String(v));return e;};
  const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  const normLng=v=>((v+180)%360+360)%360-180;
  const size=z=>T*2**z;
  function project(lat,lng,z){const n=size(z),s=Math.sin(clamp(lat,-MAX_LAT,MAX_LAT)*Math.PI/180);return {x:(normLng(lng)+180)/360*n,y:(.5-Math.log((1+s)/(1-s))/(4*Math.PI))*n};}
  function unproject(x,y,z){const n=size(z);return {lat:clamp(Math.atan(Math.sinh(Math.PI*(1-2*y/n)))*180/Math.PI,-MAX_LAT,MAX_LAT),lng:normLng(x/n*360-180)};}
  const valid=p=>!!p&&Number.isFinite(p.lat)&&Number.isFinite(p.lng)&&Math.abs(p.lat)<=MAX_LAT&&Math.abs(p.lng)<=180;
  const hasRoute=r=>valid(r?.rota?.origem)&&valid(r?.rota?.destino);
  let root,api,toast,map,tiles,overlay,coords,list,detail,form,observer,selected=null,items=[],pendingSelect=null;
  // Cadastro reutilizável: só pontos ativos, com coordenadas confirmadas e CEP validado são mapeados/vinculados.
  let points=[],pointLoadOK=false,showPoints=true,focusId=null,pendingFocus=null;
  const allowedPoint=p=>!!p&&(p.ativo===true||p.ativo===1)&&(p.confirmado===true||p.confirmado===1)&&p.validacao_cep==='validado'&&valid(p);
  const pointType=p=>String(p?.tipo||'').toLowerCase();
  const allowedRole=(p,role)=>allowedPoint(p)&&[role==='o'?'coleta':'entrega','ambos','base'].includes(pointType(p));
  const pointById=id=>points.find(p=>String(p.id)===String(id)&&allowedPoint(p));
  const addressOf=p=>String(p?.endereco||[p?.logradouro,p?.numero,p?.bairro,p?.cidade,p?.uf,p?.cep].filter(Boolean).join(', '));
  const originId=r=>r?.origem_ponto_id??r?.origem_id;
  const destId=r=>r?.destino_ponto_id??r?.destino_id;
  const roleLabel=p=>({coleta:'Coleta',entrega:'Entrega',ambos:'Coleta e entrega',base:'Base logística'}[pointType(p)]||'Ponto');

  let center={lat:-14.2,lng:-51.9},zoom=4,tileEnabled=false,tileFailed=false,ptMode=null,drag=null,frame=0,dirty=false,busy=false;
  const tileCache=new Map();let refreshToken=0,firstFit=true,baseGeo=null,basePromise=null;
  function readPoint(type){const la=form?.elements[type+'_lat']?.value?.trim(),ln=form?.elements[type+'_lng']?.value?.trim();if(!la||!ln)return null;const p={lat:Number(la),lng:Number(ln)};return valid(p)?p:null;}
  function routeDraft(){const origem=readPoint('o'),destino=readPoint('d');return origem&&destino?{origem,destino}:null;}
  function notify(msg,err=false){if(typeof toast==='function')toast(msg,err);else if(root)root.querySelector('.fg-notice').textContent=msg;}
  const button=(text,action,title)=>{const b=E('button','fg-btn',text);b.type='button';if(title){b.title=title;b.setAttribute('aria-label',title);}b.addEventListener('click',action);return b;};
  function setCenterWorld(x,y,z=zoom){const n=size(z);center=unproject(x,clamp(y,0,n),z);}
  function dimensions(){const r=map.getBoundingClientRect();return {w:r.width,h:r.height};}
  function screen(p,w,h){const c=project(center.lat,center.lng,zoom),q=project(p.lat,p.lng,zoom),n=size(zoom);let dx=q.x-c.x;dx=((dx+n/2)%n+n)%n-n/2;return {x:w/2+dx,y:h/2+q.y-c.y};}
  function screenToPoint(x,y){const {w,h}=dimensions(),c=project(center.lat,center.lng,zoom);return unproject(c.x+x-w/2,clamp(c.y+y-h/2,0,size(zoom)),zoom);}
  function schedule(){if(!frame&&root?.isConnected)frame=requestAnimationFrame(render);}
  function renderTiles(w,h){
    if(!tileEnabled){tiles.replaceChildren();tileCache.clear();return;}
    const c=project(center.lat,center.lng,zoom),n=2**zoom,left=c.x-w/2,top=c.y-h/2;
    const keys=new Set();
    const x0=Math.floor(left/T),x1=Math.floor((left+w)/T),y0=Math.max(0,Math.floor(top/T)),y1=Math.min(n-1,Math.floor((top+h)/T));
    // Somente teselas visíveis; sem prefetch, sem cache manual, sem geocodificação.
    let count=0;
    for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
      if(count++>=48)break;
      const xx=((x%n)+n)%n,key=zoom+'/'+x+'/'+y;keys.add(key);let img=tileCache.get(key);
      if(!img){img=E('img','fg-tile');img.alt='';img.draggable=false;img.referrerPolicy='strict-origin-when-cross-origin';img.src=TILE_URL.replace('{z}',zoom).replace('{x}',xx).replace('{y}',y);img.addEventListener('error',()=>{tileFailed=true;root?.querySelector('.fg-layer-status')?.replaceChildren(document.createTextNode('Alguns tiles indisponíveis; grade local ativa.'));img.style.opacity='0';},{once:true});tileCache.set(key,img);tiles.append(img);}
      img.style.transform='translate('+Math.round(x*T-left)+'px,'+Math.round(y*T-top)+'px)';
    }
    for(const [k,img] of tileCache)if(!keys.has(k)){img.remove();tileCache.delete(k);}
  }
  // Limites estaduais públicos do IBGE: referência geográfica local, sem transmitir rotas.
  const UF={"11":"RO","12":"AC","13":"AM","14":"RR","15":"PA","16":"AP","17":"TO",
    "21":"MA","22":"PI","23":"CE","24":"RN","25":"PB","26":"PE","27":"AL","28":"SE","29":"BA",
    "31":"MG","32":"ES","33":"RJ","35":"SP","41":"PR","42":"SC","43":"RS","50":"MS","51":"MT","52":"GO","53":"DF"};
  function loadBase(){
    if(baseGeo||basePromise)return;
    basePromise=fetch('/static/brazil-uf.geojson').then(r=>{if(!r.ok)throw Error('base');return r.json()}).then(data=>{
      baseGeo=(data.features||[]).map(feature=>{
        const polys=feature.geometry.type==='Polygon'?[feature.geometry.coordinates]:feature.geometry.coordinates;
        return {uf:UF[feature.properties.codarea]||'',polys:polys.map(rings=>{
          const pts=rings.flat(),xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
          return {rings,minX:Math.min(...xs),maxX:Math.max(...xs),minY:Math.min(...ys),maxY:Math.max(...ys)};
        })};
      });schedule();
    }).catch(()=>{baseGeo=[];schedule();});
  }
  function drawBase(w,h){
    const g=S('g',{class:'fg-offline-base','aria-hidden':'true'});
    for(const state of baseGeo||[]){
      let best=null,area=0;
      for(const poly of state.polys){
        const a=screen({lat:poly.minY,lng:poly.minX},w,h),b=screen({lat:poly.maxY,lng:poly.maxX},w,h);
        if(Math.max(a.x,b.x)<-10||Math.min(a.x,b.x)>w+10||Math.max(a.y,b.y)<-10||Math.min(a.y,b.y)>h+10)continue;
        const path=poly.rings.map(ring=>ring.map((v,i)=>{const q=screen({lat:v[1],lng:v[0]},w,h);return (i?'L':'M')+q.x.toFixed(1)+' '+q.y.toFixed(1)}).join(' ')+' Z').join(' ');
        if(path)g.append(S('path',{d:path,class:'fg-state-area','fill-rule':'evenodd'}));
        const next=Math.abs((b.x-a.x)*(b.y-a.y));if(next>area){area=next;best={x:(a.x+b.x)/2,y:(a.y+b.y)/2}}
      }
      if(best&&zoom<=7&&best.x>15&&best.x<w-15&&best.y>15&&best.y<h-15){const t=S('text',{x:best.x,y:best.y,class:'fg-state-label'});t.textContent=state.uf;g.append(t)}
    }
    return g;
  }
  function grid(w,h){
    const c=project(center.lat,center.lng,zoom), left=c.x-w/2, top=c.y-h/2,step=128;
    const g=S('g',{class:'fg-grid-lines'});
    for(let x=Math.floor(left/step)*step;x<left+w;x+=step){const sx=x-left;g.append(S('line',{x1:sx,y1:0,x2:sx,y2:h}));const t=S('text',{x:sx+4,y:15});t.textContent=unproject(x,c.y,zoom).lng.toFixed(3)+'°';g.append(t);}
    for(let y=Math.floor(top/step)*step;y<top+h;y+=step){const sy=y-top;g.append(S('line',{x1:0,y1:sy,x2:w,y2:sy}));const t=S('text',{x:4,y:sy+13});t.textContent=unproject(c.x,y,zoom).lat.toFixed(3)+'°';g.append(t);}
    return g;
  }
  function drawRoute(r,id,w,h,highlight,draft=false){
    if(!valid(r?.origem)||!valid(r?.destino))return;
    const a=screen(r.origem,w,h),b=screen(r.destino,w,h);
    const dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy);
    const group=S('g',{class:'fg-route'+(highlight?' is-selected':'')+(draft?' is-draft':'')});
    group.append(S('line',{x1:a.x,y1:a.y,x2:b.x,y2:b.y,class:'fg-route-halo'}));
    const line=S('line',{x1:a.x,y1:a.y,x2:b.x,y2:b.y,class:'fg-route-line'});
    group.append(line);
    if(len>19){
      const ux=dx/len,uy=dy/len,x=a.x+dx*.57,y=a.y+dy*.57,k=highlight?12:8;
      const arrow=S('path',{d:'M '+(x+ux*k)+' '+(y+uy*k)+' L '+(x-ux*k-uy*k*.65)+' '+(y-uy*k+ux*k*.65)+' L '+(x-ux*k+uy*k*.65)+' '+(y-uy*k-ux*k*.65)+' Z',class:'fg-arrow'});
      group.append(arrow);
    }
    const mk=(p,kind,label)=>{
      const m=S('g',{class:'fg-marker '+kind,transform:'translate('+p.x+' '+p.y+')',role:'button',tabindex:highlight?'0':'-1','aria-label':label+' coleta '+id});
      m.append(S('circle',{r:highlight?10:7,class:'fg-marker-ring'}),S('circle',{r:highlight?7:4,class:'fg-marker-dot'}));
      if(highlight){const t=S('text',{x:12,y:4});t.textContent=label;m.append(t);}
      if(!draft){m.addEventListener('click',e=>{e.stopPropagation();select(id);});m.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select(id);}});}
      return m;
    };
    group.append(mk(a,'origin','Origem'),mk(b,'dest','Destino'));overlay.append(group);
  }
  function drawCatalogPoint(p,w,h){
    if(!allowedPoint(p))return;
    const q=screen(p,w,h),chosen=String(p.id)===String(focusId);
    if(q.x<-20||q.x>w+20||q.y<-20||q.y>h+20)return;
    const m=S('g',{class:'fg-point-marker'+(chosen?' is-focused':''),transform:'translate('+q.x+' '+q.y+')',role:'button',tabindex:'0','aria-label':'Ponto '+String(p.nome||p.id)+', '+roleLabel(p)});
    // Losango roxo distingue local cadastrado dos círculos de origem/destino da rota.
    m.append(S('path',{d:'M 0 -10 L 9 0 L 0 10 L -9 0 Z',class:'fg-point-diamond'}));
    const t=S('title');t.textContent=String(p.nome||'Ponto #'+p.id)+' • '+roleLabel(p);m.append(t);
    if(chosen){const label=S('text',{x:13,y:4});label.textContent=String(p.nome||'Ponto #'+p.id);m.append(label);}
    m.addEventListener('click',e=>{e.stopPropagation();focusPoint(p.id);});
    m.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();focusPoint(p.id);}});
    overlay.append(m);
  }
  function showGridPoint(p,kind,w,h){if(!valid(p))return;const q=screen(p,w,h);overlay.append(S('circle',{cx:q.x,cy:q.y,r:9,class:'fg-draft-pin '+kind}));}
  function render(){
    frame=0;if(!map||!root?.isConnected)return;
    const {w,h}=dimensions();if(w<1||h<1)return;
    overlay.setAttribute('viewBox','0 0 '+w+' '+h);overlay.replaceChildren();renderTiles(w,h);
    if(!tileEnabled||tileFailed){overlay.append(drawBase(w,h));overlay.append(grid(w,h));}
    if(showPoints)for(const p of points)drawCatalogPoint(p,w,h);
    const shown=filtered();
    for(const r of shown){if(hasRoute(r)&&String(r.id)!==String(selected))drawRoute(r.rota,r.id,w,h,false);}
    const row=items.find(r=>String(r.id)===String(selected));
    if(row&&hasRoute(row)&&!dirty)drawRoute(row.rota,row.id,w,h,true);
    if(dirty){const d=routeDraft();if(d)drawRoute(d,selected,w,h,true,true);else{showGridPoint(readPoint('o'),'origin',w,h);showGridPoint(readPoint('d'),'dest',w,h);}}
    coords.textContent='Centro '+center.lat.toFixed(4)+'°, '+center.lng.toFixed(4)+'° | Zoom '+zoom;
  }
  function fit(points){
    const ps=points.filter(valid);if(!ps.length)return;
    const a=project(ps[0].lat,ps[0].lng,0),n=size(0),ww=[],hh=[];
    for(const p of ps){const v=project(p.lat,p.lng,0);ww.push(a.x+(((v.x-a.x+n/2)%n+n)%n-n/2));hh.push(v.y);}
    const spanx=Math.max(...ww)-Math.min(...ww),spany=Math.max(...hh)-Math.min(...hh),{w,h}=dimensions();
    const zx=spanx?Math.log2(Math.max(1,w-90)/spanx):MAX_Z,zy=spany?Math.log2(Math.max(1,h-90)/spany):MAX_Z;
    zoom=clamp(Math.floor(Math.min(zx,zy,16)),MIN_Z,MAX_Z);
    center=unproject((Math.max(...ww)+Math.min(...ww))/2,(Math.max(...hh)+Math.min(...hh))/2,0);schedule();
  }
  function fitAll(){const ps=filtered().filter(hasRoute).flatMap(r=>[r.rota.origem,r.rota.destino]);if(ps.length)fit(ps);else{center={lat:-14.2,lng:-51.9};zoom=4;schedule();}}
  function focusPoint(id){
    if(!root){pendingFocus=id;return false;}
    const p=pointById(id);if(!p){pendingFocus=id;return false;}
    pendingFocus=null;focusId=p.id;showPoints=true;const toggle=root.querySelector('.fg-point-toggle');if(toggle)toggle.checked=true;
    center={lat:p.lat,lng:p.lng};zoom=Math.max(zoom,12);
    renderPoints();schedule();return true;
  }
  function fitPoints(){const ps=points.filter(allowedPoint);if(ps.length){showPoints=true;root.querySelector('.fg-point-toggle').checked=true;fit(ps);}}
  function renderPoints(){
    const target=root?.querySelector('.fg-point-list');if(!target)return;
    target.replaceChildren();const good=points.filter(allowedPoint);
    root.querySelector('.fg-point-count').textContent=pointLoadOK?good.length+' elegível(is) • '+(points.length-good.length)+' não elegível(is)':'Cadastro de pontos indisponível';
    for(const p of good){
      const b=button('',()=>focusPoint(p.id));b.className='fg-point-row';b.dataset.focused=String(String(p.id)===String(focusId));b.setAttribute('aria-pressed',b.dataset.focused);
      b.append(E('strong','',p.nome||'Ponto #'+p.id),E('small','',roleLabel(p)+' • '+[p.cidade,p.uf].filter(Boolean).join(' / ')),E('small','',addressOf(p)));target.append(b);
    }
    if(!good.length)target.append(E('p','fg-empty',pointLoadOK?'Nenhum ponto ativo com coordenadas confirmadas e CEP validado. Revise os pontos no catálogo.':'A lista de pontos não pôde ser consultada. O modo manual continua disponível.'));
    root.querySelector('.fg-point-zoom').disabled=!good.length;
  }
  function zoomAt(delta,x=null,y=null){
    const {w,h}=dimensions();x=x??w/2;y=y??h/2;const p=screenToPoint(x,y),old=zoom;zoom=clamp(zoom+delta,MIN_Z,MAX_Z);if(old===zoom)return;
    const q=project(p.lat,p.lng,zoom);setCenterWorld(q.x-(x-w/2),q.y-(y-h/2));schedule();
  }
  const value=r=>String(r??'');
  function filtered(){
    if(!root)return items;
    const search=root.querySelector('.fg-search').value.trim().toLowerCase(),kind=root.querySelector('.fg-filter').value;
    return items.filter(r=>{
      if(kind==='sem_rota'&&hasRoute(r)||kind==='com_rota'&&!hasRoute(r))return false;
      if(kind&&!['sem_rota','com_rota'].includes(kind)&&String(r.status)!==kind)return false;
      return !search||[r.id,r.nome_cliente,r.endereco,r.rota?.destino?.endereco].some(v=>value(v).toLowerCase().includes(search));
    });
  }
  function listRows(){
    if(!list)return;list.replaceChildren();const shown=filtered();
    root.querySelector('.fg-count').textContent=items.length+' coleta(s) • '+items.filter(r=>!hasRoute(r)).length+' sem rota';
    root.querySelector('.fg-list-count').textContent=shown.length+' resultado(s)';
    for(const r of shown){
      const b=button('',()=>select(r.id));b.className='fg-row';b.dataset.selected=String(String(r.id)===String(selected));b.setAttribute('aria-pressed',b.dataset.selected);
      const head=E('div','fg-row-head');head.append(E('strong','', '#'+r.id+' · '+(r.nome_cliente||'Sem cliente')),E('span','fg-state',hasRoute(r)?'Rota definida':'Sem geolocalização'));b.append(head,E('small','',r.endereco||'Origem sem endereço'),E('small','',hasRoute(r)?'Destino: '+(r.rota.destino.endereco||'—'): 'Defina origem e destino manualmente.'));
      list.append(b);
    }
    if(!shown.length)list.append(E('p','fg-empty','Nenhuma coleta corresponde aos filtros.'));
  }
  function mode(type){ptMode=type;map.dataset.pick=type||'';root.querySelector('.fg-pick-note').textContent=type?'Clique no mapa para marcar '+(type==='o'?'a origem':'o destino')+'.':'As coordenadas também podem ser digitadas.';}
  function putPoint(type,p){for(const k of ['lat','lng'])form.elements[type+'_'+k].value=Number(p[k]).toFixed(6);dirty=true;schedule();}
  function refreshPointOptions(row,preserve=false){
    if(!form)return;
    for(const role of ['o','d']){
      const selectEl=form.elements[role+'_ponto_id'];if(!selectEl)continue;
      const linked=role==='o'?originId(row?.rota):destId(row?.rota);
      const wanted=preserve?selectEl.value:(linked??'');
      selectEl.replaceChildren();const empty=E('option','','Selecione um ponto com CEP validado');empty.value='';selectEl.append(empty);
      for(const p of points.filter(x=>allowedRole(x,role))){const opt=E('option','',(p.nome||'Ponto #'+p.id)+' — '+roleLabel(p)+' • '+[p.cidade,p.uf].filter(Boolean).join('/'));opt.value=String(p.id);selectEl.append(opt);}
      if(wanted!==''&&wanted!==null&&wanted!==undefined&&!Array.from(selectEl.options).some(o=>o.value===String(wanted))){
        const missing=E('option','','Ponto #'+wanted+' (indisponível para seleção)');missing.value=String(wanted);missing.disabled=true;selectEl.append(missing);
      }
      selectEl.value=wanted==null?'':String(wanted);
      selectEl.disabled=!pointLoadOK;
    }
    updateLinkButton();
  }
  function updateLinkButton(){
    const b=form?.querySelector('.fg-use-points');if(!b)return;
    const o=pointById(form.elements.o_ponto_id.value),d=pointById(form.elements.d_ponto_id.value);
    b.disabled=busy||!pointLoadOK||!allowedRole(o,'o')||!allowedRole(d,'d');
    root.querySelector('.fg-points-preview').textContent=(o?'Origem: '+addressOf(o):'Escolha a origem')+' | '+(d?'Destino: '+addressOf(d):'Escolha o destino');
  }
  function chooseRegistered(role){
    const p=pointById(form.elements[role+'_ponto_id'].value);
    if(allowedRole(p,role)){putPoint(role,p);if(role==='d')form.elements.endereco_destino.value=addressOf(p);center={lat:p.lat,lng:p.lng};schedule();}
    updateLinkButton();
  }
  async function useRegistered(){
    if(busy||selected===null)return;
    const o=pointById(form.elements.o_ponto_id.value),d=pointById(form.elements.d_ponto_id.value);
    if(!allowedRole(o,'o')||!allowedRole(d,'d')){notify('Selecione dois pontos ativos, com coordenadas confirmadas, CEP validado e tipo compatível com a operação.',true);return;}
    const id=selected;busy=true;updateLinkButton();
    try{
      await api('/ui/coletas/'+encodeURIComponent(id)+'/rota-pontos','PUT',{origem_id:o.id,destino_id:d.id});
      dirty=false;await refresh();if(String(selected)===String(id))select(id,{scroll:false});
      notify('Rota definida usando pontos cadastrados.');
    }catch(e){notify(e.message||'Falha ao vincular pontos na rota. O modo manual permanece disponível.',true);}
    finally{busy=false;updateLinkButton();}
  }
  function populate(row){
    form.hidden=!row;detail.hidden=!row;root.querySelector('.fg-empty-edit').hidden=!!row;
    if(!row){refreshPointOptions(null);mode(null);return;}
    detail.querySelector('strong').textContent='#'+row.id+' · '+(row.nome_cliente||'Coleta');
    detail.querySelector('p').textContent='Origem informada: '+(row.rota?.origem_endereco||row.endereco||'Sem endereço');
    const route=hasRoute(row)?row.rota:null;
    detail.querySelector('.fg-distance').textContent=route&&Number.isFinite(route.distancia_km)?route.distancia_km.toFixed(2)+' km em linha reta'+(Number.isFinite(route.bearing)?' • direção '+route.bearing.toFixed(0)+'°':''):'Distância não calculada';
    for(const [k,point] of [['o',route?.origem],['d',route?.destino]])for(const coord of ['lat','lng'])form.elements[k+'_'+coord].value=valid(point)?point[coord]:'';
    form.elements.endereco_destino.value=route?.destino?.endereco||'';
    root.querySelector('.fg-delete').hidden=!route;
    refreshPointOptions(row);
    const binding=root.querySelector('.fg-link-status');
    const has=o=>o!==null&&o!==undefined;
    binding.textContent=route&&(has(originId(route))||has(destId(route)))
      ?'Vínculo cadastral: origem '+(has(originId(route))?(pointById(originId(route))?.nome||'#'+originId(route)):'manual')+' • destino '+(has(destId(route))?(pointById(destId(route))?.nome||'#'+destId(route)):'manual')
      :route?'Rota manual ou sem vínculo cadastral informado.':'Vincule pontos cadastrados ou use a edição manual abaixo.';
    dirty=false;mode(null);
  }
  function select(id,options={}){
    if(!root){pendingSelect=id;return false;}
    const row=items.find(r=>String(r.id)===String(id));
    if(!row){pendingSelect=id;return false;}
    selected=row.id;pendingSelect=null;populate(row);listRows();
    if(hasRoute(row)&&!options.noFit)fit([row.rota.origem,row.rota.destino]);else schedule();
    if(options.scroll!==false)detail.scrollIntoView?.({block:'nearest',behavior:'smooth'});
    return true;
  }
  async function refresh(){
    if(!root||typeof api!=='function')return;
    const token=++refreshToken;
    try{
      const results=await Promise.allSettled([api('/ui/mapa'),api('/ui/pontos')]);if(token!==refreshToken)return;
      if(results[0].status==='rejected')throw results[0].reason;
      const out=results[0].value;items=Array.isArray(out?.coletas)?out.coletas:[];
      const catalog=results[1].status==='fulfilled'?results[1].value:null;
      pointLoadOK=Array.isArray(catalog);
      points=pointLoadOK?catalog:[];
      renderPoints();
      if(pendingFocus!==null)focusPoint(pendingFocus);
      const desired=pendingSelect??selected, row=items.find(r=>String(r.id)===String(desired));
      if(row){const awaiting=pendingSelect!==null;selected=row.id;pendingSelect=null;if(!dirty||!form||form.hidden||awaiting)populate(row);else refreshPointOptions(row,true);if(awaiting&&hasRoute(row))fit([row.rota.origem,row.rota.destino]);}
      else if(pendingSelect===null){selected=null;populate(null);if(firstFit&&focusId===null&&items.some(hasRoute))fitAll();else if(firstFit&&focusId===null&&points.some(allowedPoint))fitPoints();}
      firstFit=false;listRows();schedule();
    }catch(e){notify(e.message||'Não foi possível carregar as coletas.',true);}
  }
  async function save(ev){
    ev.preventDefault();if(busy||selected===null)return;
    const d=routeDraft(),address=form.elements.endereco_destino.value.trim();
    if(!d||!address){notify('Informe coordenadas válidas (latitude até ±85,0511°) e endereço de destino.',true);return;}
    const current=items.find(r=>String(r.id)===String(selected));
    if((originId(current?.rota)!=null||destId(current?.rota)!=null)&&!window.confirm('Salvar manualmente substituirá os vínculos com os pontos cadastrados. Continuar?'))return;
    const id=selected;busy=true;const btn=form.querySelector('[type=submit]');btn.disabled=true;updateLinkButton();
    try{await api('/ui/coletas/'+encodeURIComponent(id)+'/rota','PUT',{origem:d.origem,destino:{...d.destino,endereco:address}});dirty=false;await refresh();if(String(selected)===String(id))select(id,{scroll:false});notify('Rota geográfica salva.');}
    catch(e){notify(e.message||'Falha ao salvar a rota.',true);}finally{busy=false;btn.disabled=false;updateLinkButton();}
  }
  async function remove(){
    if(busy||selected===null||!window.confirm('Remover os pontos geográficos desta coleta? A coleta será preservada.'))return;
    const id=selected;busy=true;try{await api('/ui/coletas/'+encodeURIComponent(id)+'/rota','DELETE');dirty=false;await refresh();if(String(selected)===String(id))select(id,{scroll:false,noFit:true});notify('Rota removida.');}
    catch(e){notify(e.message||'Não foi possível remover a rota.',true);}finally{busy=false;}
  }
  function field(label,name,type='number'){
    const l=E('label','fg-field',label),i=E('input','');i.name=name;i.type=type;i.required=true;
    if(type==='number'){i.step='any';i.inputMode='decimal';i.min=name.endsWith('lat')?-MAX_LAT:-180;i.max=name.endsWith('lat')?MAX_LAT:180;}else{i.maxLength=255;i.placeholder='Ex.: Rua, número, cidade — UF';}
    l.append(i);return l;
  }
  function pointField(title,name,role){
    const label=E('label','fg-field',title),sel=E('select','fg-point-select');sel.name=name;
    sel.addEventListener('change',()=>chooseRegistered(role));label.append(sel);return label;
  }
  function mount(container,opts={}){
    if(typeof container==='string')container=document.querySelector(container);if(!container)return;
    if(root===container&&map?.isConnected){api=opts.api||api;toast=opts.toast||toast;schedule();refresh();return;}
    observer?.disconnect();root=container;api=opts.api;toast=opts.toast;root.classList.add('fg-root');root.replaceChildren();tileCache.clear();dirty=false;tileEnabled=false;tileFailed=false;firstFit=true;
    const head=E('div','fg-head');head.append(E('div','fg-heading','Mapa geográfico de coletas'),E('span','fg-count','Carregando…'));root.append(head,E('p','fg-sub','Origem, destino e sentido do deslocamento. A linha representa a menor distância, não uma rota rodoviária nem rastreamento ao vivo.'));
    const columns=E('div','fg-columns'),pane=E('div','fg-map-pane'),side=E('aside','fg-side');columns.append(pane,side);root.append(columns);
    const controls=E('div','fg-tools');controls.append(button('＋',()=>zoomAt(1),'Aumentar zoom'),button('−',()=>zoomAt(-1),'Reduzir zoom'),button('Enquadrar rotas',fitAll),button('Brasil',()=>{center={lat:-14.2,lng:-51.9};zoom=4;schedule();}));
    const tileBtn=button('Mapa de ruas OSM',()=>{tileEnabled=!tileEnabled;tileFailed=false;tileBtn.textContent=tileEnabled?'Ocultar mapa de ruas':'Mapa de ruas OSM';tileBtn.setAttribute('aria-pressed',String(tileEnabled));root.querySelector('.fg-layer-status').textContent=tileEnabled?'Mapa de ruas externo ativo; endereços e marcadores ficam locais.':'Base geográfica IBGE local, sem requisições externas.';schedule();});tileBtn.setAttribute('aria-pressed','false');controls.append(tileBtn);pane.append(controls);
    map=E('div','fg-map');map.tabIndex=0;map.setAttribute('aria-label','Mapa geográfico: arraste, use as setas ou os botões de zoom');tiles=E('div','fg-tiles');overlay=S('svg',{class:'fg-overlay','aria-hidden':'false'});
    map.append(tiles,overlay);const att=E('div','fg-attribution');att.append('© ');const l=E('a','', 'OpenStreetMap contributors');l.href='https://www.openstreetmap.org/copyright';l.target='_blank';l.rel='noopener noreferrer';att.append(l,' · ');const policy=E('a','','Política de uso');policy.href='https://operations.osmfoundation.org/policies/tiles/';policy.target='_blank';policy.rel='noopener noreferrer';att.append(policy,' · Limites: IBGE');map.append(att);pane.append(map);
    coords=E('div','fg-coords','');pane.append(coords,E('p','fg-layer-status','Base geográfica IBGE local, sem requisições externas.'),E('p','fg-privacy','Ao ativar OSM, somente teselas públicas da área visível são solicitadas. Sem busca externa por endereço ou envio da rota.'));
    const legends=E('div','fg-legends');legends.append(E('span','origin','● Origem'),E('span','dest','● Destino'),E('span','direction','➝ Sentido da linha'));legends.append(E('span','catalog','◆ Ponto elegível'));pane.append(legends);
    const catalogBox=E('details','fg-catalog');catalogBox.open=true;
    const catalogTitle=E('summary','fg-catalog-title','Pontos cadastrados');catalogTitle.append(E('span','fg-point-count','Carregando...'));catalogBox.append(catalogTitle);
    const catalogControls=E('div','fg-catalog-controls'),toggleLabel=E('label','fg-catalog-toggle'),pointToggle=E('input','fg-point-toggle');pointToggle.type='checkbox';pointToggle.checked=showPoints;
    toggleLabel.append(pointToggle,' Mostrar pontos no mapa');pointToggle.addEventListener('change',()=>{showPoints=pointToggle.checked;schedule();});
    const cp=button('Enquadrar pontos',fitPoints);cp.classList.add('fg-point-zoom');cp.disabled=true;catalogControls.append(toggleLabel,cp);
    catalogBox.append(catalogControls,E('p','fg-pick-note-static','Somente pontos ativos, com coordenadas confirmadas e CEP validado aparecem no mapa e nos seletores. CEP pendente ou divergente não permite reutilização.'),E('div','fg-point-list'));pane.append(catalogBox);
    const filters=E('div','fg-filters');const search=E('input','fg-search');search.placeholder='Buscar por ID, cliente ou endereço';search.setAttribute('aria-label','Buscar coleta');const filter=E('select','fg-filter');filter.setAttribute('aria-label','Filtrar coletas');
    for(const [v,t] of [['','Todas as coletas'],['com_rota','Com rota'],['sem_rota','Sem geolocalização'],['pendente','Pendentes'],['em_coleta','Em coleta'],['coletada','Coletadas'],['cancelada','Canceladas']]){const o=E('option','',t);o.value=v;filter.append(o);}
    filters.append(search,filter,button('Atualizar',refresh));side.append(filters,E('span','fg-list-count',''));list=E('div','fg-list');side.append(list);
    search.addEventListener('input',()=>{listRows();schedule();});filter.addEventListener('change',()=>{listRows();schedule();});
    side.append(E('p','fg-empty-edit','Selecione uma coleta para cadastrar ou consultar sua rota.'));
    detail=E('div','fg-detail');detail.hidden=true;detail.append(E('strong',''),E('p',''),E('p','fg-distance'));side.append(detail);
    form=E('form','fg-form');form.hidden=true;
    const linkedBox=E('div','fg-link-box');
    linkedBox.append(E('strong','','Usar pontos cadastrados'),E('p','fg-link-status','Selecione uma coleta.'),pointField('Ponto de origem','o_ponto_id','o'),pointField('Ponto de destino','d_ponto_id','d'),E('p','fg-points-preview',''));
    const bind=button('Usar pontos cadastrados',useRegistered);bind.classList.add('fg-use-points','fg-primary');bind.disabled=true;linkedBox.append(bind,E('p','fg-pick-note-static','A seleção mostra a prévia; só o botão acima grava o vínculo. CEP pendente ou divergente fica fora da seleção. Use a edição manual quando necessário.'));form.append(linkedBox,E('p','fg-manual-title','Edição manual (alternativa)'));
    for(const [prefix,title] of [['o','Origem'],['d','Destino']]){
      const block=E('div','fg-field-block');const titlebar=E('div','fg-block-head');titlebar.append(E('strong','',title),button('Marcar no mapa',()=>mode(prefix)));const pairs=E('div','fg-pairs');pairs.append(field('Latitude',prefix+'_lat'),field('Longitude',prefix+'_lng'));block.append(titlebar,pairs);form.append(block);
    }
    form.append(field('Endereço de destino','endereco_destino','text'),E('p','fg-pick-note','As coordenadas também podem ser digitadas.'));
    const actions=E('div','fg-actions'),submit=E('button','fg-btn','Salvar rota manual');submit.type='submit';actions.append(submit);const del=button('Remover rota',remove);del.classList.add('fg-delete');actions.append(del);form.append(actions);side.append(form,E('p','fg-notice',''));
    form.addEventListener('submit',save);form.addEventListener('input',()=>{dirty=true;schedule();});
    // Arrastar e ampliar preservam o ponto sob o cursor; seleção exige clique sem arrasto.
    map.addEventListener('pointerdown',e=>{if(e.target.closest?.('.fg-marker,.fg-point-marker,.fg-attribution'))return;drag={x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY,moved:false};map.setPointerCapture(e.pointerId);});
    map.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.moved||=Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)>4;drag.x=e.clientX;drag.y=e.clientY;if(drag.moved){const c=project(center.lat,center.lng,zoom);setCenterWorld(c.x-dx,c.y-dy);schedule();}});
    map.addEventListener('pointerup',e=>{if(drag&&!drag.moved&&ptMode&&selected!==null){const r=map.getBoundingClientRect();putPoint(ptMode,screenToPoint(e.clientX-r.left,e.clientY-r.top));mode(null);}drag=null;});
    map.addEventListener('pointercancel',()=>{drag=null;});
    let wheelTime=0;map.addEventListener('wheel',e=>{e.preventDefault();if(Date.now()-wheelTime<110)return;wheelTime=Date.now();const r=map.getBoundingClientRect();zoomAt(e.deltaY<0?1:-1,e.clientX-r.left,e.clientY-r.top);},{passive:false});
    map.addEventListener('keydown',e=>{if(e.key==='+'||e.key==='-'){e.preventDefault();zoomAt(e.key==='+'?1:-1);}const d={ArrowLeft:[-70,0],ArrowRight:[70,0],ArrowUp:[0,-70],ArrowDown:[0,70]}[e.key];if(d){e.preventDefault();const c=project(center.lat,center.lng,zoom);setCenterWorld(c.x+d[0],c.y+d[1]);schedule();}});
    if(typeof ResizeObserver!=='undefined'){observer=new ResizeObserver(schedule);observer.observe(map);}
    loadBase();if(pendingSelect!==null)select(pendingSelect);refresh();
  }
  window.FilaGeo={mount,refresh,select,focusPoint,project,unproject,hasRoute,allowedPoint,allowedRole};
})();

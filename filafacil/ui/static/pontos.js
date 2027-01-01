/* Cadastro reutilizável de pontos, apenas chamadas explícitas ao backend local.
   Os dados externos são apresentados como texto (não HTML). */
(() => {
  "use strict";
  const instances=new WeakMap();
  let last;
  const tipos={coleta:"Coleta",entrega:"Entrega",ambos:"Coleta e entrega",base:"Base operacional"};
  const UFS=["AC","AL","AP","AM","BA","CE","DF","ES","GO","MA","MT","MS","MG","PA","PB","PR","PE","PI","RJ","RN","RS","RO","RR","SC","SP","SE","TO"];
  const has=v=>v!==null&&v!==undefined&&v!=="";
  const node=(tag,cls,text)=>{
    const n=document.createElement(tag);
    if(cls)n.className=cls;
    if(has(text))n.textContent=String(text);
    return n;
  };
  const add=(parent,tag,cls,text)=>{const el=node(tag,cls,text);parent.append(el);return el;};
  const btn=(label,fn,cls="secondary")=>{
    const el=node("button",cls,label);
    el.type="button";el.addEventListener("click",fn);return el;
  };
  const cleanCep=value=>String(value||"").replace(/\D/g,"").slice(0,8);
  const cepFormat=value=>{const digits=cleanCep(value);return digits.length>5?digits.slice(0,5)+"-"+digits.slice(5):digits;};
  const normalize=text=>String(text||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
  const coord=(value,limit)=>has(value)&&Number.isFinite(Number(value))&&Math.abs(Number(value))<=limit?Number(value):null;
  const hasCoords=p=>coord(p.lat,90)!==null&&coord(p.lng,180)!==null;
  const cepOK=p=>p.validacao_cep===true||["validado","confirmado","ok","valido","validado_cep","viacep"].includes(normalize(p.validacao_cep));
  const stateOf=p=>p.ativo===false?"inativo":p.confirmado===true&&hasCoords(p)&&cepOK(p)?"validado":"pendente";
  const labels={validado:"Validado",pendente:"Pendente",inativo:"Inativo"};
  const chip=(text,kind)=>node("span","fpt-chip fpt-"+kind,text);
  const textOr=(value,fallback="Não informado")=>has(value)?String(value):fallback;
  function mount(container,{api,toast=()=>{},onFocus=()=>{}}={}){
    if(!container||typeof api!=="function")throw new Error("Cadastro de pontos requer container e função api.");
    if(instances.has(container)){const instance=instances.get(container);last=instance;instance.refresh();return instance;}
    container.replaceChildren();
    const layout=add(container,"div","fpt-layout");
    const formPanel=add(layout,"section","panel fpt-form-panel");
    const formTitle=add(formPanel,"h2","","Novo ponto");
    add(formPanel,"p","fpt-muted","Cadastre o endereço uma vez e reutilize-o nas operações de coleta e entrega.");
    const form=add(formPanel,"form","fpt-form");
    const fields={};
    const grid=add(form,"div","fpt-fields");
    const field=(name,title,parent=grid,options={})=>{
      const label=add(parent,"label",options.wide?"fpt-wide":"");
      add(label,"span","",title);
      const input=add(label,options.values?"select":"input","");
      input.name=name;fields[name]=input;
      if(options.values){
        const first=add(input,"option","","Selecione");first.value="";
        for(const [val,txt] of Object.entries(options.values)){const o=add(input,"option","",txt);o.value=val;}
      }else{
        input.type=options.type||"text";
        if(options.placeholder)input.placeholder=options.placeholder;
        if(options.maxlength)input.maxLength=options.maxlength;
        if(options.inputMode)input.inputMode=options.inputMode;
        if(has(options.min))input.min=String(options.min);
        if(has(options.max))input.max=String(options.max);
        if(options.step)input.step=options.step;
        if(options.autocomplete)input.autocomplete=options.autocomplete;
      }
      if(options.required)input.required=true;
      return input;
    };
    field("nome","Nome do ponto",grid,{required:true,maxlength:120,wide:true,placeholder:"Ex.: Centro de distribuição"});
    field("tipo","Tipo de ponto",grid,{required:true,values:tipos,wide:true});
    const cepRow=add(grid,"div","fpt-wide fpt-cep-row");
    const cepInput=field("cep","CEP",cepRow,{required:true,maxlength:9,inputMode:"numeric",placeholder:"00000-000",autocomplete:"postal-code"});
    const cepBtn=btn("Consultar CEP",()=>consultarCep());cepRow.append(cepBtn);
    add(grid,"small","fpt-wide fpt-muted","Ao consultar, somente os 8 dígitos do CEP são enviados pelo servidor ao provedor de endereços. A localização retornada é aproximada, não o pin exato do imóvel.");
    const feedback=add(grid,"div","fpt-wide fpt-feedback");feedback.hidden=true;feedback.setAttribute("role","status");feedback.setAttribute("aria-live","polite");
    field("logradouro","Logradouro",grid,{maxlength:160,wide:true,autocomplete:"address-line1"});
    field("numero","Número",grid,{maxlength:30,placeholder:"Ex.: 500 ou s/n"});
    field("bairro","Bairro",grid,{maxlength:100});
    field("cidade","Cidade",grid,{maxlength:100,autocomplete:"address-level2"});
    field("uf","UF",grid,{values:Object.fromEntries(UFS.map(uf=>[uf,uf]))});
    field("complemento","Complemento (opcional)",grid,{maxlength:160,wide:true,autocomplete:"address-line2"});
    const coords=add(form,"fieldset","fpt-coords");
    add(coords,"legend","","Coordenadas no mapa");
    add(coords,"p","fpt-muted","O CEP pode sugerir uma região aproximada. Ajuste as coordenadas do acesso correto da operação, depois confirme a posição.");
    const coordGrid=add(coords,"div","fpt-fields");
    field("lat","Latitude",coordGrid,{type:"number",min:-90,max:90,step:"any",placeholder:"Ex.: -23.5505"});
    field("lng","Longitude",coordGrid,{type:"number",min:-180,max:180,step:"any",placeholder:"Ex.: -46.6333"});
    const check=(parent,name,label)=>{
      const l=add(parent,"label","fpt-check");
      const input=add(l,"input","");input.type="checkbox";input.name=name;fields[name]=input;
      add(l,"span","",label);return input;
    };
    const preview=add(coords,"a","secondary link-button","Conferir coordenadas no mapa de ruas ↗");
    preview.target="_blank";preview.rel="noopener noreferrer";preview.hidden=true;
    add(coords,"small","fpt-muted","O link externo envia somente as coordenadas ao mapa; não envia o nome, CEP ou endereço cadastrado.");
    check(coords,"confirmado","Confirmei a posição no mapa");
    const note=add(coords,"small","fpt-muted","Sem confirmação da localização, o ponto permanece pendente para planejamento.");
    check(form,"ativo","Ponto ativo");
    const actions=add(form,"div","fpt-actions");
    const submit=add(actions,"button","primary","Salvar ponto");submit.type="submit";
    const cancel=btn("Cancelar edição",()=>reset());cancel.hidden=true;actions.append(cancel);
    const listPanel=add(layout,"section","panel fpt-list-panel");
    const titleRow=add(listPanel,"div","section-head");
    const heading=add(titleRow,"div","");
    add(heading,"h2","","Pontos cadastrados");
    const count=add(heading,"p","fpt-muted","Carregando pontos...");
    const refreshBtn=btn("Atualizar",()=>refresh().catch(report));titleRow.append(refreshBtn);
    const filters=add(listPanel,"div","fpt-filters");
    const label=add(filters,"label","");add(label,"span","","Buscar ponto");
    const search=add(label,"input","");search.type="search";search.placeholder="Nome, endereço, cidade ou CEP";
    const statusLabel=add(filters,"label","");add(statusLabel,"span","","Situação");
    const statusFilter=add(statusLabel,"select","");
    for(const [k,v] of Object.entries({"":"Todas",...labels})){const o=add(statusFilter,"option","",v);o.value=k;}
    const list=add(listPanel,"div","fpt-list");list.setAttribute("aria-live","polite");
    let rows=[],editingId=null,busy=false,lookupSeq=0,loadSeq=0;
    function report(error){toast(error?.message||"Não foi possível concluir a operação.",true);}
    function setFeedback(text,kind="neutral"){feedback.className="fpt-wide fpt-feedback fpt-"+kind;feedback.textContent=text||"";feedback.hidden=!text;}
    function syncCoords(){
      const valid=hasCoords({lat:fields.lat.value,lng:fields.lng.value});
      fields.confirmado.disabled=!valid;
      preview.hidden=!valid;
      if(valid){const lat=Number(fields.lat.value),lng=Number(fields.lng.value);
        preview.href="https://www.openstreetmap.org/?mlat="+encodeURIComponent(lat)+"&mlon="+encodeURIComponent(lng)+"#map=18/"+encodeURIComponent(lat)+"/"+encodeURIComponent(lng);
      }else preview.removeAttribute("href");
      if(!valid)fields.confirmado.checked=false;
      note.textContent=fields.confirmado.checked?"Localização marcada como conferida. O CEP mantém sua validação separada.":"Sem confirmação da localização, o ponto permanece pendente para planejamento.";
    }
    function invalidatePosition(){
      fields.confirmado.checked=false;syncCoords();
    }
    for(const key of ["cep","logradouro","numero","bairro","cidade","uf","complemento","lat","lng"]){
      fields[key].addEventListener("input",()=>{
        if(key==="cep"){
          fields.cep.value=cepFormat(fields.cep.value);
          ++lookupSeq; // uma resposta para um CEP anterior nunca preenche o CEP atual
          setFeedback("CEP alterado. Consulte novamente para validar.","pending");
        }
        invalidatePosition();
      });
    }
    fields.confirmado.addEventListener("change",syncCoords);
    function reset(){
      editingId=null;++lookupSeq;form.reset();fields.ativo.checked=true;fields.tipo.value="coleta";
      formTitle.textContent="Novo ponto";submit.textContent="Salvar ponto";cancel.hidden=true;
      setFeedback("");syncCoords();
    }
    function edit(p){
      ++lookupSeq;editingId=p.id;
      for(const key of ["nome","tipo","cep","logradouro","numero","bairro","cidade","uf","complemento","lat","lng"]){
        fields[key].value=key==="cep"?cepFormat(p[key]):has(p[key])?String(p[key]):"";
      }
      fields.confirmado.checked=p.confirmado===true;fields.ativo.checked=p.ativo!==false;syncCoords();
      formTitle.textContent="Editar ponto";submit.textContent="Salvar alterações";cancel.hidden=false;
      setFeedback(cepOK(p)?"CEP validado anteriormente. Revise o endereço e a posição se necessário.":"Validação de CEP pendente.",""+(cepOK(p)?"validado":"pendente"));
      formPanel.scrollIntoView({behavior:"smooth",block:"start"});fields.nome.focus();
    }
    async function consultarCep(){
      const cep=cleanCep(fields.cep.value);
      if(cep.length!==8){setFeedback("Informe um CEP com 8 dígitos.","pendente");fields.cep.focus();return;}
      if(cepBtn.disabled)return;
      const seq=++lookupSeq;
      cepBtn.disabled=true;setFeedback("Consultando o CEP...");
      try{
        const data=await api("/ui/pontos/cep/"+encodeURIComponent(cep),"GET");
        if(seq!==lookupSeq||cleanCep(fields.cep.value)!==cep)return;
        if(!data||typeof data!=="object")throw Error("Consulta não retornou um endereço válido.");
        for(const key of ["logradouro","bairro","cidade","uf"])if(has(data[key]))fields[key].value=String(data[key]);
        // Não substituir coordenadas manuais já digitadas. Uma sugestão de CEP
        // nunca é tratada como confirmação de entrada, portaria ou imóvel.
        if(!has(fields.lat.value)&&!has(fields.lng.value)&&hasCoords(data)){
          fields.lat.value=String(data.lat);fields.lng.value=String(data.lng);
        }
        invalidatePosition();
        const suggestion=hasCoords(data)?" Sugestão de coordenadas aproximadas disponível; revise no mapa.":" Sem coordenadas sugeridas; preencha se souber a posição.";
        setFeedback((data.aviso|| (cepOK(data)?"CEP encontrado.":"Validação de CEP pendente."))+suggestion,cepOK(data)?"validado":"pendente");
      }catch(error){if(seq===lookupSeq)setFeedback(error?.message||"CEP não pôde ser consultado. Confira os dados.","pendente");}
      finally{cepBtn.disabled=false;}
    }
    function payload(){
      const cep=cleanCep(fields.cep.value);
      if(cep.length!==8)throw Error("Informe um CEP com 8 dígitos.");
      if(!fields.nome.value.trim()||!Object.hasOwn(tipos,fields.tipo.value))throw Error("Nome e tipo são obrigatórios.");
      const lat=coord(fields.lat.value,90),lng=coord(fields.lng.value,180);
      if(has(fields.lat.value)!==has(fields.lng.value))throw Error("Preencha latitude e longitude juntas ou deixe ambas vazias.");
      if((has(fields.lat.value)&&lat===null)||(has(fields.lng.value)&&lng===null))throw Error("Coordenadas fora do intervalo permitido.");
      return {nome:fields.nome.value.trim(),tipo:fields.tipo.value,cep,
        logradouro:fields.logradouro.value.trim(),numero:fields.numero.value.trim(),
        bairro:fields.bairro.value.trim(),cidade:fields.cidade.value.trim(),uf:fields.uf.value,
        complemento:fields.complemento.value.trim(),
        lat,lng,confirmado:fields.confirmado.checked&&lat!==null&&lng!==null,ativo:fields.ativo.checked};
    }
    async function save(ev){
      ev.preventDefault();if(busy)return;
      let data;
      try{data=payload();}catch(error){report(error);return;}
      const id=editingId;
      busy=true;submit.disabled=true;setFeedback("Salvando ponto...");
      try{
        await api(id===null?"/ui/pontos":"/ui/pontos/"+encodeURIComponent(id),id===null?"POST":"PUT",data);
        reset();toast(id===null?"Ponto cadastrado.":"Ponto atualizado.");
        await refresh();
      }catch(error){setFeedback(error.message||"Erro ao salvar.","pendente");report(error);}
      finally{busy=false;submit.disabled=false;}
    }
    async function togglePoint(p,button){
      const next=p.ativo===false;
      button.disabled=true;
      try{await api("/ui/pontos/"+encodeURIComponent(p.id)+"/status","PATCH",{ativo:next});toast(next?"Ponto ativado.":"Ponto desativado.");await refresh();}
      catch(error){report(error);}finally{button.disabled=false;}
    }
    function render(){
      list.replaceChildren();
      const term=normalize(search.value);
      const filtered=rows.filter(p=>(!statusFilter.value||stateOf(p)===statusFilter.value)&&(!term||
        normalize([p.nome,tipos[p.tipo],p.endereco,p.logradouro,p.numero,p.bairro,p.cidade,p.uf,p.cep,cepFormat(p.cep)].filter(has).join(" ")).includes(term)));
      const active=rows.filter(p=>p.ativo!==false).length;
      count.textContent=filtered.length+" de "+rows.length+" ponto(s) · "+active+" ativo(s)";
      if(!filtered.length){add(list,"div","empty",rows.length?"Nenhum ponto corresponde aos filtros.":"Nenhum ponto cadastrado. Utilize o formulário para começar.");return;}
      for(const p of filtered){
        const card=add(list,"article","fpt-point");
        const top=add(card,"div","fpt-point-head");
        const title=add(top,"div","");add(title,"h3","",textOr(p.nome));add(title,"small","fpt-muted",tipos[p.tipo]||textOr(p.tipo));
        const status=stateOf(p);top.append(chip(labels[status],status));
        const address=p.endereco||[p.logradouro,p.numero,p.bairro,[p.cidade,p.uf].filter(has).join(" / ")].filter(has).join(", ");
        add(card,"p","fpt-address",textOr(address,"Endereço não informado"));
        const meta=add(card,"div","fpt-meta-chips");
        meta.append(chip("CEP "+textOr(cepFormat(p.cep)),cepOK(p)?"validado":"pendente"));
        meta.append(chip(p.confirmado===true&&hasCoords(p)?"Posição confirmada":"Posição pendente",p.confirmado===true&&hasCoords(p)?"validado":"pendente"));
        if(hasCoords(p)){
          add(card,"small","fpt-muted",Number(p.lat).toFixed(5)+", "+Number(p.lng).toFixed(5));
          if(p.fonte_coord)add(card,"small","fpt-muted","Origem das coordenadas: "+p.fonte_coord+(p.confirmado===true?"":" (não confirmadas)"));
        }
        const tools=add(card,"div","fpt-actions");
        tools.append(btn("Editar",()=>edit(p),"secondary"));
        const map=btn("Ver no mapa",()=>{try{Promise.resolve(onFocus(p.id)).catch(report);}catch(error){report(error);}},"secondary");
        map.disabled=!hasCoords(p);if(map.disabled)map.title="Sem coordenadas cadastradas.";
        tools.append(map);
        const statusBtn=btn(p.ativo===false?"Ativar":"Desativar",()=>togglePoint(p,statusBtn),"text-btn");
        tools.append(statusBtn);
      }
    }
    async function refresh(){
      const seq=++loadSeq;refreshBtn.disabled=true;
      try{
        const data=await api("/ui/pontos","GET");
        if(seq!==loadSeq)return [];
        if(!Array.isArray(data))throw Error("Resposta inválida ao listar pontos.");
        rows=data;render();return rows.slice();
      }catch(error){if(seq===loadSeq){count.textContent="Não foi possível atualizar os pontos.";if(!rows.length){list.replaceChildren(node("div","empty",error.message||"Falha ao listar pontos."));}}throw error;}
      finally{if(seq===loadSeq)refreshBtn.disabled=false;}
    }
    form.addEventListener("submit",save);search.addEventListener("input",render);statusFilter.addEventListener("change",render);
    reset();
    const instance={refresh,get pontos(){return rows.slice();}};
    instances.set(container,instance);last=instance;
    instance.ready=refresh().catch(report);
    return instance;
  }
  window.FilaPontos=Object.freeze({mount,refresh(container){const i=container?instances.get(container):last;return i?i.refresh():Promise.resolve([]);}});
})();

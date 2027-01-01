/* Apresentação de resultados locais: cada valor vindo da API é texto, nunca HTML. */
(() => {
  "use strict";
  const labels = {
    codigo:"Código", cliente:"Cliente", endereco:"Endereço", prazo:"Prazo", status:"Status",
    entrega:"Entrega", ocorrencia:"Ocorrência", reclamacao:"Reclamação", comprovante:"Comprovante",
    escalacao_humana:"Revisão humana", indeterminado:"Indeterminado", desconhecido:"Desconhecido",
    baixa:"Baixa", media:"Média", alta:"Alta", critica:"Crítica", normal:"Normal",
    neutro:"Neutro", urgente:"Urgente", insatisfeito:"Insatisfeito",
    pedir_clarificacao:"Solicitar esclarecimento", revisar_registro:"Revisar registro",
    encaminhar_humano:"Encaminhar para atendimento humano", informado:"Informado",
    inferido:"Inferido", ausente:"Ausente", conflito:"Conflito", desconhecido_confirmado:"Desconhecido confirmado",
    classificacao:"Classificação", extracao:"Extração de campos", sumarizacao:"Resumo operacional",
    resposta_interna:"Resposta interna", transformacao:"Registro padronizado",
    ok:"Validada", timeout:"Tempo esgotado", invalido:"Saída inválida", limite:"Limite atingido",
    provedor:"Falha no provedor", rapido:"Rápido", detalhado:"Detalhado"
  };
  const has = value => value !== undefined && value !== null;
  const label = value => has(value) ? (Object.hasOwn(labels,String(value)) ? labels[String(value)] : String(value)) : "Não informado";
  const strings = value => Array.isArray(value) ? value : [];
  const create = (tag,cls,text) => {
    const el=document.createElement(tag);
    if(cls) el.className=cls;
    if(has(text)) el.textContent=String(text);
    return el;
  };
  const heading = (tag,text) => create(tag,"fp-heading",text);
  const add = (parent,tag,cls,text) => {const n=create(tag,cls,text);parent.append(n);return n;};
  const block = (parent,title) => {
    const part=add(parent,"section","fp-block");
    part.append(heading("h4",title));return part;
  };
  const tone = (value) => ["alta","media","pedir_clarificacao","ausente","conflito"].includes(value) ? "warn" :
    ["critica","encaminhar_humano","invalido","timeout","provedor","limite"].includes(value) ? "danger" :
    ["ok","informado","baixa","revisar_registro"].includes(value) ? "good" : "neutral";
  const chip = (text,kind="neutral") => create("span","fp-chip fp-"+kind,text);
  const factValue = fact => fact !== null && typeof fact==="object" && !Array.isArray(fact) ? fact.valor : fact;
  const evidence = (parent,fact) => {
    if(!fact || typeof fact!=="object") return;
    const bits=[];
    if(has(fact.fonte)) bits.push("Fonte: "+(/^m\d+$/.test(String(fact.fonte)) ? "mensagem "+String(fact.fonte).slice(1) : String(fact.fonte)));
    if(has(fact.trecho)) bits.push("Trecho: “"+String(fact.trecho)+"”");
    if(bits.length) add(parent,"small","fp-source",bits.join(" · "));
    if(fact.justificativa) add(parent,"small","fp-meta",fact.justificativa);
  };
  const cards = (parent,items) => {
    const grid=add(parent,"div","fp-cards");
    for (const [name,raw] of items) {
      const card=add(grid,"div","fp-card");
      const fact=raw !== null && typeof raw==="object" && !Array.isArray(raw) ? raw : null;
      const value=factValue(raw);
      add(card,"span","fp-label",name);
      add(card,"strong","fp-value",has(value) ? label(value) : "Não informado");
      if(fact && fact.estado) card.append(chip(label(fact.estado),tone(fact.estado)));
      evidence(card,fact);
    }
    return grid;
  };
  const list = (parent,title,items,emptyText="Nenhum declarado") => {
    if(!Array.isArray(items)) return;
    const sec=block(parent,title);
    if(!items.length) add(sec,"p","fp-muted",emptyText);
    else {
      const ul=add(sec,"ul","fp-list");
      items.forEach(item=>add(ul,"li","",has(item)?label(item):"Não informado"));
    }
  };
  const callout = (parent,title,text,kind="neutral") => {
    const card=add(parent,"section","fp-callout fp-"+kind);
    card.append(heading("h4",title));
    if(has(text) && text!=="") add(card,"p","",text);
    return card;
  };
  const prepare = (container,kicker,title,subtitle) => {
    if(!container) return null;
    container.hidden=false;
    container.replaceChildren();
    const root=add(container,"div","fp-result");
    root.setAttribute("aria-label",title);
    const header=add(root,"header","fp-header");
    add(header,"p","fp-kicker",kicker);
    header.append(heading("h3",title));
    add(header,"p","fp-muted",subtitle);
    return root;
  };
  const details = (parent,title) => {
    const d=add(parent,"details","fp-details");
    add(d,"summary","",title);
    return d;
  };
  const showConfidence = (root,value) => {
    if(typeof value!=="number" || !Number.isFinite(value) || value<0 || value>1) return;
    const sec=block(root,"Confiança estimada");
    const row=add(sec,"div","fp-confidence");
    const progress=add(row,"meter","fp-meter");
    progress.min=0;progress.max=1;progress.value=value;
    progress.setAttribute("aria-label","Confiança estimada pela simulação");
    const pct=new Intl.NumberFormat("pt-BR",{style:"percent",maximumFractionDigits:1}).format(value);
    add(row,"strong","fp-confidence-value",pct);
    add(sec,"small","fp-meta","Indicador fornecido pela simulação; não equivale a probabilidade calibrada.");
  };
  function renderTriagem(container,result) {
    const root=prepare(container,"TRIAGEM LOCAL","Resultado da triagem","Simulação com contrato validado quando há resultado; nenhuma ação real executada.");
    if(!root) return;
    const x=result?.triagem;
    if(!x || typeof x!=="object") {
      callout(root,"Revisão humana recomendada",result?.erro || "Não há triagem validada para apresentar.","danger");
    } else {
      const badges=add(root,"div","fp-badges");
      if(has(x.tipo)) badges.append(chip("Tipo: "+label(x.tipo)));
      if(has(x.prioridade)) badges.append(chip("Prioridade: "+label(x.prioridade),tone(x.prioridade)));
      if(has(x.tom)) badges.append(chip("Tom: "+label(x.tom)));
      if(has(x.resumo)) add(block(root,"Resumo"),"p","fp-reading",x.resumo);
      if(has(x.proxima_acao)) callout(root,"Próxima ação",x.proxima_acao,x.intervencao_humana?"warn":"neutral");
      if(typeof x.intervencao_humana==="boolean")
        callout(root,x.intervencao_humana?"Revisão humana necessária":"Sem intervenção humana indicada",
          x.justificativa || "Nenhuma justificativa adicional fornecida.",x.intervencao_humana?"danger":"good");
      cards(block(root,"Identificação"),[["Código",x.codigo],["Cliente",x.cliente]]);
      showConfidence(root,x.confianca);
      list(root,"Campos faltantes",x.campos_ausentes);
      list(root,"Falhas registradas",x.falhas);
    }
    const tech=details(root,"Critérios e detalhes técnicos da execução");
    if(has(result?.fallback)) add(tech,"p","fp-meta",result.fallback?"Perfil alternativo utilizado.":"Perfil inicial utilizado; sem fallback informado.");
    if(x) add(tech,"p","fp-meta","O resultado passou pelas verificações do contrato; identificadores são validados contra a entrada. Fontes individuais não são retornadas neste contrato.");
    const attempts=strings(result?.tentativas);
    if(attempts.length) {
      const section=add(tech,"div","fp-attempts");
      attempts.forEach(a=>{
        const line=add(section,"div","fp-attempt");
        add(line,"strong","",(has(a.perfil)?label(a.perfil):"Perfil")+" · tentativa "+(has(a.tentativa)?a.tentativa:"—"));
        line.append(chip(label(a.status),tone(a.status)));
        if(has(a.modelo)) add(line,"small","fp-meta","Modelo: "+a.modelo);
        const metrics=[];
        if(typeof a.latencia_ms==="number") metrics.push(a.latencia_ms+" ms");
        if(has(a.tokens_entrada)) metrics.push(a.tokens_entrada+" tokens de entrada");
        if(has(a.tokens_saida)) metrics.push(a.tokens_saida+" tokens de saída");
        if(has(a.custo_estimado)) metrics.push("Custo estimado: "+a.custo_estimado);
        if(metrics.length) add(line,"small","fp-meta",metrics.join(" · "));
      });
    }
  }
  function renderPrompts(container,result,task) {
    const info=result?.saida;
    const title=label(info?.tarefa || task || "Resultado");
    const root=prepare(container,"PROMPTS OPERACIONAIS",title,"Resposta simulada para revisão do operador, com dados confirmados e inferências identificadas.");
    if(!root) return;
    const x=info?.resultado;
    if(!x || typeof x!=="object" || Array.isArray(x)) {
      callout(root,"Resultado indisponível",result?.erro || "Nenhuma saída estruturada recebida.","danger");return;
    }
    if(has(x.resumo)) add(block(root,"Resumo"),"p","fp-reading",x.resumo);
    const categories=[];
    if(has(x.tipo)) categories.push(["Tipo",x.tipo]);
    if(has(x.prioridade)) categories.push(["Prioridade",x.prioridade]);
    if(categories.length) cards(block(root,"Classificação"),categories);
    if(has(x.acao)) callout(root,"Próxima ação",label(x.acao),tone(x.acao));
    if(x.pergunta) callout(root,"Informação a esclarecer",x.pergunta,"warn");
    if(factValue(x.tipo)==="escalacao_humana" || x.acao==="encaminhar_humano")
      callout(root,"Revisão humana necessária","Encaminhe o caso a um operador. Esta simulação não executa ações reais.","danger");
    if(typeof x.concluido==="boolean")
      callout(root,x.concluido?"Registro pronto para revisão":"Registro ainda não concluído",x.concluido?"Confira os campos antes de qualquer ação.":"Há dados a esclarecer ou revisão humana indicada.",x.concluido?"good":"warn");
    if(x.campos && typeof x.campos==="object" && !Array.isArray(x.campos)) {
      const entries=Object.entries(x.campos);
      if(entries.length) cards(block(root,"Campos e fontes"),entries.map(([key,val])=>[label(key),val]));
      const missing=entries.filter(([,f])=>["ausente","conflito"].includes(f?.estado)).map(([key])=>key);
      if(!Array.isArray(x.lacunas)) list(root,"Campos faltantes",missing);
    }
    list(root,"Campos faltantes",x.lacunas);
    if(x.conflitos && typeof x.conflitos==="object" && Object.keys(x.conflitos).length) {
      const part=block(root,"Valores conflitantes");
      for (const [key,values] of Object.entries(x.conflitos)) {
        if(!values || typeof values!=="object") continue;
        add(part,"strong","fp-label",label(key));
        const ul=add(part,"ul","fp-list");
        Object.entries(values).forEach(([value,source])=>add(ul,"li","",value+" · Fonte: "+source));
      }
    }
    const tech=details(root,"Rubrica de validação e detalhes técnicos");
    if(has(info.versao)) add(tech,"p","fp-meta","Versão do prompt: "+info.versao);
    if(has(x.caso)) add(tech,"p","fp-meta","Caso: "+x.caso);
    const v=result?.validacao;
    if(typeof v?.aprovado==="boolean") {
      tech.append(chip(v.aprovado?"Validação aprovada":"Validação rejeitada",v.aprovado?"good":"danger"));
      if(v.aprovado) add(tech,"p","fp-meta","Critérios aplicados: JSON válido, campos exigidos, coerência, fatos sustentados pela entrada e ação adequada. A aprovação refere-se ao contrato, não à precisão de um modelo real.");
    }
    if(has(v?.tentativas)) add(tech,"p","fp-meta","Tentativas: "+v.tentativas);
    list(tech,"Erros da validação",v?.erros,"Nenhum erro final informado");
  }
  window.FilaPresentation=Object.freeze({renderTriagem,renderPrompts});
})();

"""Gera o painel local a partir do status registrado; não inventa avanço dos módulos."""
from datetime import datetime
from html import escape
import json
import re
import subprocess
import sys
import webbrowser
from pathlib import Path
from filafacil.config import PROJECT_ROOT

DOCS = PROJECT_ROOT / "docs"
ESTADOS = {"validado":"Validado localmente","simulado":"Validado em simulação","pendente":"Local pronto · etapa externa pendente"}


def gerar(atualizar_testes=False):
    origem = DOCS / "progresso.json"
    estado = json.loads(origem.read_text(encoding="utf-8"))
    if atualizar_testes:
        # O total vem da execução observada, não da quantidade estimada de testes.
        r = subprocess.run([sys.executable,"-B","-m","pytest","-q","-p","no:cacheprovider"],
                           cwd=PROJECT_ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
        print(r.stdout,r.stderr)
        aprovados = re.findall(r"(\d+) passed",r.stdout)
        falhas = re.findall(r"(\d+) failed",r.stdout)
        n = int(aprovados[-1]) if aprovados else 0
        erros = int(falhas[-1]) if falhas else 0
        estado["testes"] = {"aprovados":n,"total":n+erros,"resultado":"aprovado" if r.returncode==0 else "erro"}
        estado["atualizado"] = datetime.now().astimezone().isoformat(timespec="seconds")
        estado["historico"].append({"hora":estado["atualizado"],"evento":f"Nova execução: {n} aprovados; resultado {'ok' if r.returncode==0 else 'com falhas'}. "})
        origem.write_text(json.dumps(estado,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    e=escape
    modulos=estado["modulos"]
    locais=sum(m["estado"]=="validado" for m in modulos)
    simulados=sum(m["estado"]=="simulado" for m in modulos)
    pendentes=sum(m["estado"]=="pendente" for m in modulos)
    testes=estado["testes"]
    cards=[]
    for m in modulos:
        cards.append(f"""<article class="module {e(m['estado'])}" data-state="{e(m['estado'])}">
<div class="top"><span class="number">{e(m['id'])}</span><span class="badge">{e(ESTADOS[m['estado']])}</span></div>
<h2>{e(m['nome'])}</h2><p>{e(m['entrega'])}</p>
<div class="evidence">{e(m['evidencia'])}</div>
<p class="pending"><b>Próximo passo / limite:</b> {e(m['pendencia'])}</p>
<div class="command"><code>{e(m['comando'])}</code><button class="copy" type="button">Copiar</button></div>
<a href="{e(m['documentacao'],quote=True)}">Abrir documentação →</a>
</article>""")
    hist="".join(f"<li><time>{e(h['hora'])}</time><span>{e(h['evento'])}</span></li>" for h in reversed(estado["historico"]))
    tela = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="30"><title>FilaFácil | Evolução</title>
<style>
:root{{--bg:#0b1220;--panel:#142033;--line:#2a3a55;--text:#f1f5f9;--muted:#afbdd1;--green:#5ee4aa;--blue:#7ab5ff;--amber:#f7c267}}*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,Segoe UI,sans-serif}}main{{max-width:1370px;margin:auto;padding:30px 24px 60px}}header{{display:flex;justify-content:space-between;align-items:flex-start;gap:20px;border-bottom:1px solid var(--line);padding-bottom:22px}}.brand{{font-size:12px;text-transform:uppercase;letter-spacing:2px;color:var(--blue);font-weight:800}}h1{{font-size:clamp(28px,4vw,44px);line-height:1.15;margin:8px 0}}p{{margin:8px 0;color:var(--muted)}}.live{{border:1px solid var(--line);padding:9px 13px;border-radius:8px;white-space:nowrap;color:var(--green)}}.metrics{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:24px 0}}.metric{{padding:19px;background:var(--panel);border:1px solid var(--line);border-radius:12px}}.metric strong{{display:block;font-size:30px;line-height:1.1;margin:4px 0 7px}}.metric small{{color:var(--muted)}}.notice{{border:1px solid #775d30;background:#251e18;padding:14px 16px;border-radius:10px;color:var(--amber)}}.filters{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:24px 0 12px}}button{{font:inherit;color:var(--text);background:#1c2a43;border:1px solid var(--line);padding:8px 12px;border-radius:8px;cursor:pointer}}button:hover,button.active{{background:#2d4770;border-color:var(--blue)}}input{{background:var(--panel);color:var(--text);border:1px solid var(--line);padding:9px 12px;border-radius:8px;min-width:210px;font:inherit}}.grid{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}}.module{{display:flex;flex-direction:column;min-width:0;background:var(--panel);border:1px solid var(--line);border-top:3px solid var(--blue);border-radius:12px;padding:19px}}.module.validado{{border-top-color:var(--green)}}.module.pendente{{border-top-color:var(--amber)}}.top{{display:flex;gap:8px;align-items:center;justify-content:space-between}}.number{{font-weight:800;font-size:22px;color:var(--blue)}}.badge{{font-size:11px;border-radius:20px;padding:5px 8px;background:#243952;color:var(--blue);font-weight:700}}.validado .badge{{color:var(--green);background:#163a34}}.pendente .badge{{color:var(--amber);background:#453322}}h2{{font-size:19px;line-height:1.26;margin:12px 0 3px}}.evidence{{font-weight:700;color:var(--green);margin-top:7px}}.pending{{font-size:13px;flex:1}}.command{{display:flex;gap:6px;align-items:center;background:#0c1626;border-radius:7px;padding:8px;margin:9px 0 12px;min-width:0}}code{{font-size:11px;overflow-wrap:anywhere;flex:1;color:#d0e7ff}}.copy{{font-size:11px;padding:6px}}a{{color:var(--blue);text-decoration:none}}a:hover{{text-decoration:underline}}.history{{padding:22px;background:var(--panel);border:1px solid var(--line);border-radius:12px;margin-top:26px}}.history ul{{list-style:none;padding:0}}.history li{{display:flex;gap:12px;border-top:1px solid var(--line);padding:12px 0}}time{{color:var(--blue);min-width:110px;font-size:12px}}[hidden]{{display:none!important}}@media(max-width:950px){{.grid{{grid-template-columns:repeat(2,1fr)}}.metrics{{grid-template-columns:repeat(2,1fr)}}}}@media(max-width:610px){{main{{padding:16px}}header{{display:block}}.live{{display:inline-block;margin-top:10px}}.grid{{grid-template-columns:1fr}}.metrics{{gap:8px}}.metric{{padding:12px}}.metric strong{{font-size:25px}}}}
</style></head><body><main><header><div><div class="brand">FilaFácil Logística · Mundo Dev</div><h1>Painel de evolução</h1><p>Uma trilha, dez módulos, um projeto. Estado verificável do desenvolvimento.</p></div><div class="live">● Registro local<br><small>{e(estado['atualizado'])}</small></div></header>
<section class="metrics"><div class="metric"><small>PDFs analisados</small><strong>{estado['pdfs']}</strong>{estado['paginas']} páginas</div><div class="metric"><small>Módulos com código local</small><strong>{len(modulos)}/{estado['pdfs']}</strong>não significa aprovação externa</div><div class="metric"><small>Testes integrados</small><strong>{testes['aprovados']}/{testes['total']}</strong>{e(testes['resultado'])}</div><div class="metric"><small>Estado dos módulos</small><strong>{locais} · {simulados} · {pendentes}</strong>locais · simulação · externo</div></section>
<div class="notice"><a href="RELATORIO-TESTES.html"><b>Abrir relatório detalhado dos testes →</b></a><br><b>Limites da validação:</b> {e(estado['restricoes'])}</div>
<div class="filters"><button class="active" data-filter="todos">Todos</button><button data-filter="validado">Validados localmente</button><button data-filter="simulado">Simulados</button><button data-filter="pendente">Pendências externas</button><input id="busca" placeholder="Buscar módulo ou recurso" aria-label="Buscar"></div>
<div class="grid">{''.join(cards)}</div><section class="history"><h2>Histórico verificável</h2><ul>{hist}</ul><p>O painel é atualizado pelo comando <code>python -m filafacil.progresso --testar</code>. A página recarrega a cada 30 segundos. O status dos módulos exige registro explícito de uma nova validação; não avança sozinho.</p></section></main>
<script>let st='todos';const cards=[...document.querySelectorAll('.module')],input=document.querySelector('#busca');function atualizar(){{const q=input.value.toLowerCase();for(const c of cards)c.hidden=!((st==='todos'||c.dataset.state===st)&&c.textContent.toLowerCase().includes(q))}}document.querySelectorAll('[data-filter]').forEach(b=>b.onclick=()=>{{st=b.dataset.filter;document.querySelectorAll('[data-filter]').forEach(x=>x.classList.toggle('active',x===b));atualizar()}});input.oninput=atualizar;document.querySelectorAll('.copy').forEach(b=>b.onclick=async()=>{{const v=b.previousElementSibling.textContent;try{{await navigator.clipboard.writeText(v);b.textContent='Copiado'}}catch{{const t=document.createElement('textarea');t.value=v;document.body.appendChild(t);t.select();document.execCommand('copy');t.remove();b.textContent='Copiado'}}setTimeout(()=>b.textContent='Copiar',1200)}})</script></body></html>"""
    destino = DOCS / "ACOMPANHAMENTO.html"
    destino.write_text(tela,encoding="utf-8")
    return destino


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description="Atualiza o painel local do FilaFácil.")
    p.add_argument("--testar",action="store_true")
    p.add_argument("--abrir",action="store_true")
    a=p.parse_args()
    destino=gerar(a.testar)
    print(destino)
    if a.abrir: webbrowser.open(destino.as_uri())

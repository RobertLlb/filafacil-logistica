"""Roda testes offline e produz relatório legível de cada caso."""
from datetime import datetime
from collections import Counter
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys,xml.etree.ElementTree as ET,json
from filafacil.config import PROJECT_ROOT

def gerar():
    docs=PROJECT_ROOT/"docs"
    with TemporaryDirectory() as pasta:
        xml=Path(pasta)/"resultado.xml"
        p=subprocess.run([sys.executable,"-B","-m","pytest","-q","-p","no:cacheprovider","--junitxml",str(xml)],
            cwd=PROJECT_ROOT,capture_output=True,text=True,encoding="utf-8",errors="replace")
        print(p.stdout)
        if not xml.exists():raise RuntimeError("Pytest não produziu relatório.")
        tree=ET.parse(xml)
        cases=[]
        for c in tree.findall(".//testcase"):
            grupo=c.attrib.get("classname","").split(".")[-1]
            nome=c.attrib.get("name","")
            status="FALHOU" if c.find("failure") is not None or c.find("error") is not None else "IGNORADO" if c.find("skipped") is not None else "PASSOU"
            cases.append({"grupo":grupo,"teste":nome,"status":status,"tempo":float(c.attrib.get("time",0))})
        cont=Counter(c["status"] for c in cases)
        grupos=sorted(set(c["grupo"] for c in cases))
        agora=datetime.now().astimezone().isoformat(timespec="seconds")
        gemfile=docs/"06-modelos-inferencia/GEMINI-CONEXAO.json"
        gemini=json.loads(gemfile.read_text(encoding="utf-8")) if gemfile.exists() else {}
        gemnota="Catálogo Gemini: HTTP "+str(gemini.get("http","não verificado"))+"; "+str(gemini.get("modelos_retornados",0))+" modelos. Inferência e faturamento ainda não validados."
        md=[f"# Resultado dos testes — FilaFácil\n\nExecução: {agora}\n\n**{cont['PASSOU']}/{len(cases)} aprovados; {cont['FALHOU']} falhas; {cont['IGNORADO']} ignorados.**\n", "Todos os testes automatizados usam dados fictícios, banco em memória/temporário e mocks.\n", gemnota+"\n", "## Testes por arquivo\n"]
        seções=[]
        for grupo in grupos:
            cs=[c for c in cases if c["grupo"]==grupo]
            n=sum(c["status"]=="PASSOU" for c in cs)
            md.append(f"### {grupo} — {n}/{len(cs)}\n| Teste | Resultado | Segundos |\n|---|---|---:|")
            linhas=[]
            for c in cs:
                md.append(f"| {c['teste'].replace('|','/')} | {c['status']} | {c['tempo']:.3f} |")
                linhas.append(f"<tr><td>{escape(c['teste'])}</td><td class=\"{escape(c['status'])}\">{escape(c['status'])}</td><td>{c['tempo']:.3f}s</td></tr>")
            seções.append(f"<details {'open' if n!=len(cs) else ''}><summary>{escape(grupo)} · {n}/{len(cs)}</summary><table><thead><tr><th>Teste</th><th>Resultado</th><th>Tempo</th></tr></thead><tbody>{''.join(linhas)}</tbody></table></details>")
        (docs/"RELATORIO-TESTES.md").write_text("\n".join(md)+"\n",encoding="utf-8")
        html=f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FilaFácil — Testes</title><style>body{{background:#0b1220;color:#eef3ff;font:15px/1.5 system-ui,Segoe UI,sans-serif;margin:0}}main{{max-width:1100px;margin:auto;padding:28px 18px}}h1{{font-size:36px}}p{{color:#a9b9d1}}.stats{{display:flex;gap:12px;flex-wrap:wrap}}.card{{background:#142033;border:1px solid #2c3b54;border-radius:10px;padding:16px;min-width:140px;flex:1}}.card b{{display:block;font-size:27px;color:#72e5ae}}details{{background:#142033;border:1px solid #2c3b54;border-radius:8px;margin:9px 0;padding:12px;overflow:auto}}summary{{font-size:16px;cursor:pointer;font-weight:650}}table{{width:100%;border-collapse:collapse;margin-top:12px}}td,th{{padding:8px;text-align:left;border-top:1px solid #2c3b54;overflow-wrap:anywhere}}.PASSOU{{color:#72e5ae;font-weight:700}}.FALHOU{{color:#ff9292}}a{{color:#91baff}}button{{font:inherit;background:#1c2a43;color:#eef3ff;border:1px solid #2c3b54;border-radius:7px;padding:8px;cursor:pointer}}</style></head><body><main><a href="ACOMPANHAMENTO.html">← Painel de evolução</a><h1>Relatório de testes</h1><p>Execução {escape(agora)} · dados fictícios e mocks</p><div class="stats"><div class="card"><b>{len(cases)}</b>Total</div><div class="card"><b>{cont['PASSOU']}</b>Aprovados</div><div class="card"><b>{cont['FALHOU']}</b>Falhas</div><div class="card"><b>{cont['IGNORADO']}</b>Ignorados</div></div><p>{escape(gemnota)}</p><button onclick="document.querySelectorAll('details').forEach(d=>d.open=true)">Expandir todos os testes</button> <button onclick="document.querySelectorAll('details').forEach(d=>d.open=false)">Recolher</button><h2>Testes por arquivo</h2>{''.join(seções)}<p>Para gerar novamente: python -m filafacil.relatorio_testes</p></main></body></html>"""
        (docs/"RELATORIO-TESTES.html").write_text(html,encoding="utf-8")
        print("Relatório:",docs/"RELATORIO-TESTES.html")
        return cont, len(cases), p.returncode

if __name__=="__main__":
    _,_,status=gerar()
    raise SystemExit(status)

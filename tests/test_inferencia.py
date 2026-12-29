import json, time
import pytest
from pydantic import ValidationError
from filafacil.ai.inferencia import ServicoInferencia, Solicitacao, Triagem, ProvedorMock
from filafacil.ai.inferencia.contratos import FerramentaEntrada, Perfil
from filafacil.ai.inferencia.provedores import RespostaProvedor, LimiteProvedor
from filafacil.ai.inferencia.ferramentas import executar_ferramenta
from filafacil.ai.inferencia.avaliacao import comparativo

def test_triagem_critica_e_grounding():
    with ServicoInferencia() as s:
        r=s.inferir(Solicitacao(mensagem="Acidente na coleta COL-999."))
    assert r.triagem.prioridade=="critica" and r.triagem.intervencao_humana
    assert r.tentativas[0].perfil=="detalhado" and r.tentativas[0].custo_estimado is None

def test_contrato_rejeita_inconsistencia():
    r=ProvedorMock().gerar(Solicitacao(mensagem="roubo COL-123"), None, 1)
    d=json.loads(r.texto)
    d["intervencao_humana"]=False
    with pytest.raises(ValidationError):
        Triagem.model_validate(d)

def test_fallback_e_rejeicao():
    class Ruim:
        def gerar(self,*args):return RespostaProvedor("não JSON")
    with ServicoInferencia(Ruim(),ProvedorMock(),tentativas_por_perfil=2) as s:
        r=s.inferir(Solicitacao(mensagem="status PED-123"))
    assert r.fallback and len(r.tentativas)==3 and r.triagem.codigo=="PED-123"
    with ServicoInferencia(Ruim(),Ruim(),tentativas_por_perfil=1) as s:
        r=s.inferir(Solicitacao(mensagem="status PED-123"))
    assert r.triagem is None and r.erro and len(r.tentativas)==2

def test_rate_limit_e_timeout():
    class Lento:
        def gerar(self,*args):
            time.sleep(.05)
            return RespostaProvedor("{}")
    with ServicoInferencia(Lento(),ProvedorMock(),timeout_s=.01) as s:
        r=s.inferir(Solicitacao(mensagem="entrega"))
    assert r.tentativas[0].status=="timeout"
    class Limitado:
        def gerar(self,*args):raise LimiteProvedor()
    with ServicoInferencia(Limitado(),ProvedorMock()) as s:
        r=s.inferir(Solicitacao(mensagem="entrega"))
    assert r.fallback and r.tentativas[0].status=="limite"

def test_custo_com_tarifa_configurada_e_telemetria():
    class Contado:
        def gerar(self, solicitacao, perfil, timeout_s):
            r=ProvedorMock().gerar(solicitacao, perfil, timeout_s)
            return RespostaProvedor(r.texto, 1000, 1000)
    perfil=Perfil(nome="teste",modelo="mock",contexto_maximo=4000,temperature=0,top_p=1,max_tokens=100,custo_entrada_milhao=1,custo_saida_milhao=2)
    with ServicoInferencia(Contado(),rapido=perfil) as s:
        r=s.inferir(Solicitacao(mensagem="entrega PED-123"),perfil=perfil)
    assert r.tentativas[0].custo_estimado==pytest.approx(.003)
    assert "PED-123" not in r.tentativas[0].model_dump_json()

def test_ferramentas_e_avaliacao():
    assert executar_ferramenta(FerramentaEntrada(operacao="consultar_status",codigo="TESTE-001")).sucesso
    assert not executar_ferramenta(FerramentaEntrada(operacao="consultar_status",codigo="REAL")).sucesso
    rel=comparativo()
    assert set(rel)=={"roteamento","rapido","detalhado"}
    assert all(x["casos"]==12 and x["json_validos_pct"]==100 for x in rel.values())


def test_multiplos_codigos_exigem_clarificacao():
    with ServicoInferencia() as s:
        r=s.inferir(Solicitacao(mensagem="PED-100 ou PED-200?"))
    assert r.triagem.codigo is None and r.triagem.intervencao_humana

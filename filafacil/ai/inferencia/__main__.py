"""CLI offline: demonstração, contrato JSON Schema e benchmark."""
import argparse, json
from .contratos import Solicitacao, Triagem
from .servico import ServicoInferencia
from .avaliacao import comparativo

def main():
    p=argparse.ArgumentParser(description="FilaFácil: triagem simulada")
    p.add_argument("--mensagem", default="Qual o status da entrega PED-123? Cliente: Ana Fictícia.")
    p.add_argument("--avaliar", action="store_true")
    p.add_argument("--schema", action="store_true")
    args=p.parse_args()
    if args.avaliar:
        dados=comparativo()
    elif args.schema:
        dados=Triagem.model_json_schema()
    else:
        with ServicoInferencia() as s:
            dados=s.inferir(Solicitacao(mensagem=args.mensagem)).model_dump()
    print(json.dumps(dados,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()

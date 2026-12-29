"""Demonstração por terminal com dados fictícios (sem chamadas de IA reais)."""
import argparse
import json
from .biblioteca import BIBLIOTECA
from .fluxo import Atendimento, MotorPrompts

def mostrar(objeto):
    print(json.dumps(objeto, ensure_ascii=False, indent=2))

def main():
    parser=argparse.ArgumentParser(description="FilaFácil - módulo 07, demo offline")
    parser.add_argument("--interativo", action="store_true")
    args=parser.parse_args()
    caso=Atendimento("DEMO-01")
    motor=MotorPrompts()
    if args.interativo:
        while True:
            try:
                entrada=input("Mensagem (fictícia; sair encerra): ")
            except (EOFError, KeyboardInterrupt):
                break
            if entrada.lower()=="sair": break
            caso.receber(entrada)
            mostrar(motor.executar("resposta_interna",caso))
    else:
        for entrada in ("Entrega; código: FIC-01; cliente: Cliente Exemplo",
                        "endereço: Rua Fictícia, 10; prazo: amanhã",
                        "status: pendente"):
            caso.receber(entrada)
            print(">>",entrada)
            mostrar(motor.executar("resposta_interna", caso))
        for tarefa in BIBLIOTECA:
            mostrar(motor.executar(tarefa,caso))

if __name__=="__main__":
    main()

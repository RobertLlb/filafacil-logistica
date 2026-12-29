"""Interface de terminal: coleta entradas e delega as operações ao serviço."""
import json
from .integracao import ErroAPI
from .repository import ErroArquivo


def exibir(dados):
    if not dados:
        print("Nenhuma coleta encontrada.")
        return
    print(json.dumps(dados, ensure_ascii=False, indent=2))


async def menu(servico):
    try:
        await servico.iniciar()
    except ErroArquivo as erro:
        # Não permitir gravações sobre um arquivo inválido nesta sessão.
        print(f"Erro de arquivo: {erro}")
        return
    while True:
        print("\n=== FilaFácil Acadêmica ===")
        print("1 Cadastrar | 2 Listar | 3 Filtrar status | 4 Filtrar prioridade")
        print("5 Atualizar status | 6 Resumo | 7 Excluir | 8 Buscar cliente | 9 Sair")
        try:
            opcao = input("Opção: ").strip()
            if opcao == "1":
                nome = input("Nome: ")
                endereco = input("Endereço: ")
                pacotes = int(input("Pacotes: "))
                prioridade = input("Prioridade baixa/media/alta: ")
                cep = input("CEP: ") if servico.intermediario else None
                exibir(await servico.cadastrar(nome, endereco, pacotes, prioridade, cep=cep))
            elif opcao == "2":
                exibir(servico.listar())
            elif opcao == "3":
                exibir(servico.listar(status=input("Status pendente/em_rota/concluida: ").strip()))
            elif opcao == "4":
                exibir(servico.listar(prioridade=input("Prioridade: ").strip()))
            elif opcao == "5":
                exibir(await servico.atualizar(int(input("ID: ")), input("Novo status: ").strip()))
            elif opcao == "6":
                exibir(servico.resumo())
            elif opcao == "7":
                identificador = int(input("ID: "))
                if input("Confirmar exclusão (s/N): ").casefold() == "s":
                    await servico.remover(identificador)
                    print("Coleta removida.")
            elif opcao == "8":
                exibir(servico.listar(nome=input("Cliente: ").strip()))
            elif opcao == "9":
                print("Até logo!")
                return
            else:
                print("Opção inválida.")
        except (ValueError, ErroArquivo, ErroAPI) as erro:
            print(f"Erro: {erro}")
        except (EOFError, KeyboardInterrupt):
            return

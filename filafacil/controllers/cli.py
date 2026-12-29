"""Controller de terminal: organiza entrada e apresentação, sem acesso ao banco."""
from filafacil.services import coletas as service
from filafacil.integrations import cep as integracao

def ler_numero(mensagem):
    """Insiste na entrada numérica sem encerrar o programa."""
    while True:
        try:
            return int(input(mensagem))
        except ValueError:
            print("Digite apenas números.")


def mostrar(coletas):
    if len(coletas) == 0:
        print("Nenhuma coleta encontrada.")
        return
    for coleta in coletas:
        print(coleta)


def menu():
    """Menu em loop; cada opção encaminha as regras à camada de serviço."""
    while True:
        print("\n=== FilaFácil Logística ===")
        print("1 - Cadastrar coleta")
        print("2 - Listar todas")
        print("3 - Filtrar por status")
        print("4 - Filtrar por prioridade")
        print("5 - Buscar por cliente")
        print("6 - Atualizar status")
        print("7 - Deletar coleta")
        print("8 - Resumo operacional")
        print("9 - Sair")

        opcao = input("Escolha uma opção: ")

        try:
            if opcao == "1":
                nome = input("Nome do cliente: ")
                cep = input("CEP da coleta: ")
                endereco_base = integracao.buscar_endereco_por_cep(cep)
                numero = input("Número e complemento: ")
                endereco = f"{endereco_base}, {numero}"
                print(f"Endereço montado: {endereco}")
                pacotes = ler_numero("Quantidade de pacotes: ")
                prioridade = input("Prioridade (baixa/media/alta): ").lower()
                coleta = service.cadastrar_coleta(nome, endereco, pacotes, prioridade)
                print(f"Coleta cadastrada: {coleta}")
            elif opcao == "2":
                mostrar(service.listar_coletas())
            elif opcao == "3":
                status = input("Status (pendente/em_coleta/coletada/cancelada): ").lower()
                mostrar(service.filtrar_por_status(status))
            elif opcao == "4":
                prioridade = input("Prioridade (baixa/media/alta): ").lower()
                mostrar(service.filtrar_por_prioridade(prioridade))
            elif opcao == "5":
                nome = input("Parte do nome do cliente: ")
                mostrar(service.filtrar_por_cliente(nome))
            elif opcao == "6":
                coleta_id = ler_numero("ID da coleta: ")
                status = input("Novo status: ").lower()
                coleta = service.mudar_status(coleta_id, status)
                print(f"Atualizada: {coleta}")
            elif opcao == "7":
                coleta_id = ler_numero("ID da coleta para deletar: ")
                service.remover_coleta(coleta_id)
                print("Coleta deletada.")
            elif opcao == "8":
                resumo = service.resumo_operacional()
                print(f"Total de coletas: {resumo['total_coletas']}")
                print(f"Total de pacotes: {resumo['total_pacotes']}")
                print("Por status:")
                for status, quantidade in resumo["por_status"].items():
                    print(f"  {status}: {quantidade}")
                print("Por prioridade:")
                for prioridade, quantidade in resumo["por_prioridade"].items():
                    print(f"  {prioridade}: {quantidade}")
            elif opcao == "9":
                print("Até logo!")
                break
            else:
                print("Opção inválida, tente de novo.")
        except ValueError as erro:
            print(f"Erro: {erro}")


if __name__ == "__main__":
    menu()

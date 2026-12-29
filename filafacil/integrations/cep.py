import requests


def buscar_endereco_por_cep(cep):
    cep_limpo = "".join(caractere for caractere in cep if caractere.isdigit())
    if len(cep_limpo) != 8:
        raise ValueError("CEP deve ter 8 números.")

    try:
        resposta = requests.get(
            f"https://viacep.com.br/ws/{cep_limpo}/json/", timeout=10
        )
        resposta.raise_for_status()
        dados = resposta.json()
    except requests.RequestException:
        raise ValueError("Não consegui consultar o CEP agora. Tente de novo.")

    if dados.get("erro"):
        raise ValueError("CEP não encontrado.")

    partes = [dados["logradouro"], dados["bairro"], dados["localidade"], dados["uf"]]
    return ", ".join(parte for parte in partes if parte)

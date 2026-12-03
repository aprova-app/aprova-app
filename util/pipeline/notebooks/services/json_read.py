import json
from pathlib import Path

def limpar_json(dados: dict | list | str) -> dict | list | str :
    """
    Remove caracteres de espaço não separável (`\\xa0`) de todos os valores
    textuais presentes em uma estrutura JSON.

    A função percorre recursivamente dicionários e listas, substituindo o
    caractere `\\xa0` por um espaço comum (`" "`) em todas as strings
    encontradas. Valores de outros tipos (int, float, bool, None, etc.)
    permanecem inalterados.

    Args:
        dados (dict | list | str | Any):
            Estrutura de dados representando um JSON ou qualquer outro valor.

    Returns:
        dict | list | str | Any:
            Estrutura equivalente à de entrada, contendo todas as strings
            normalizadas.

    Examples:
        >>> limpar_json({"nome": "João\\xa0Silva"})
        {'nome': 'João Silva'}

        >>> limpar_json(["A\\xa0B", {"cidade": "São\\xa0Paulo"}])
        ['A B', {'cidade': 'São Paulo'}]

        >>> limpar_json(10)
        10
    """
    if isinstance(dados, dict):
        return {
            chave: limpar_json(valor)
            for chave, valor in dados.items()
        }

    if isinstance(dados, list):
        return [
            limpar_json(item)
            for item in dados
        ]

    if isinstance(dados, str):
        return dados.replace("\xa0", " ")

    return dados

def carrega_json(file_path: Path, enc: str = "utf-8"):
    """
    Carrega um arquivo JSON, normaliza seu conteúdo e o retorna.

    A função verifica se o caminho informado existe e corresponde a um
    arquivo. Caso positivo, o conteúdo é carregado utilizando a codificação
    especificada e, em seguida, é processado pela função `limpar_json` para
    substituir caracteres de espaço não separável (`\\xa0`) por espaços
    comuns em todas as strings da estrutura.

    Args:
        file_path (Path):
            Caminho para o arquivo JSON.

        enc (str, optional):
            Codificação utilizada na leitura do arquivo.
            O padrão é `"utf-8"`.

    Returns:
        dict | list | None:
            O conteúdo do arquivo JSON após a normalização, ou `None` caso
            o arquivo não exista ou o caminho não represente um arquivo.

    Examples:
        >>> dados = carrega_json(Path("dados.json"))

        >>> if dados is not None:
        ...     print("Arquivo carregado com sucesso.")
        ... else:
        ...     print("Arquivo não encontrado.")
    """
    data = None

    if file_path.exists() and file_path.is_file():
        with open(file_path, "r", encoding=enc) as json_file:
            data = json.load(json_file)

        data = limpar_json(data)

    return data
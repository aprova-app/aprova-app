import subprocess

from src.config.settings import DATA_SOURCE, BASE_DIR


def clone_repository():
    if not DATA_SOURCE:
        raise ValueError("A variável DATA_SOURCE não foi configurada.")

    # Pasta data na raiz do projeto
    data_dir = BASE_DIR / "data"

    # Se o repositório já foi clonado, pula a operação
    if data_dir.exists() and (data_dir / ".git").exists():
        print(f"Repositório já clonado em: {data_dir}. Pulando clone.")
        return

    data_dir.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "git",
        "clone",
        DATA_SOURCE,
        str(data_dir)
    ]

    try:
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True
        )

        print(f"Repositório clonado com sucesso em: {data_dir}")

    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"Erro ao clonar repositório: {error.stderr}"
        ) from error


if __name__ == "__main__":
    clone_repository()
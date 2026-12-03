from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError, SQLAlchemyError
import pandas as pd


def conexao(
    host: str,
    user: str,
    password: str,
    database: str,
    port: int = 5432,
) -> Engine:
    """
    Cria e valida uma conexão com o PostgreSQL.

    Args:
        host: Host do banco.
        user: Usuário.
        password: Senha.
        database: Nome do banco.
        port: Porta do PostgreSQL.

    Returns:
        Engine do SQLAlchemy.

    Raises:
        ConnectionError: Caso não seja possível conectar ao banco.
    """

    url = (
        f"postgresql+psycopg2://"
        f"{user}:{password}@"
        f"{host}:{port}/"
        f"{database}"
    )

    try:
        engine = create_engine(
            url,
            pool_pre_ping=True,  # Verifica conexões inválidas do pool
            future=True
        )

        # Testa a conexão
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        return engine

    except OperationalError as e:
        raise ConnectionError(
            "Não foi possível conectar ao PostgreSQL."
        ) from e

    except SQLAlchemyError as e:
        raise ConnectionError(
            "Erro ao criar a Engine do SQLAlchemy."
        ) from e


def salvar_df(df: pd.DataFrame, eng: Engine, table_name: str) -> None:
    df.to_sql(
        name=table_name,
        con=eng,
        if_exists='append',
        index=False #,
        # method="multi",
        # chunksize=1000
    )
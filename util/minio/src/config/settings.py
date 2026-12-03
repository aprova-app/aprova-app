
import os
from pathlib import Path

from dotenv import load_dotenv

# Diretório raiz da aplicação
BASE_DIR = Path(__file__).resolve().parents[2]

# Carrega variáveis de ambiente
load_dotenv(override=False)

# MinIO
MINIO_CONFIG = {
    "endpoint": os.getenv("MINIO_ENDPOINT"),
    "access_key": os.getenv("MINIO_USER"),
    "secret_key": os.getenv("MINIO_PASSWORD"),
    "secure": os.getenv("MINIO_USE_SSL", "False").lower() == "true"
}

BUCKET_NAME = os.getenv("BUCKET_NAME")

# Origem dos arquivos
DATA_SOURCE = os.getenv("DATA_SOURCE")

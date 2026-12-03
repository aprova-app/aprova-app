from src.config import settings
from src.extractors.image_extractor import clone_repository
from src.loaders.minio_loader import MinIOLoader
from src.loaders.image_loader import ImageLoader


def main():

    print("Iniciando MinIO Load...", flush=True)

    print(
        f"Endpoint inicial: {settings.MINIO_CONFIG['endpoint']}",
        flush=True
    )

    # 1. Clone do repositório
    clone_repository()

    print(
        f"Endpoint após clone: {settings.MINIO_CONFIG['endpoint']}",
        flush=True
    )

    # 2. Conexão com MinIO
    minio_loader = MinIOLoader(**settings.MINIO_CONFIG)

    print(
        f"Cliente MinIO: {minio_loader.client._base_url}",
        flush=True
    )

    client = minio_loader.connect(settings.BUCKET_NAME)

    print("Conexão com MinIO realizada!", flush=True)

    # 3. Diretório das imagens
    public_dir = settings.BASE_DIR / "data" / "public"

    # 4. Upload das imagens
    image_loader = ImageLoader(
        client=client,
        bucket_name=settings.BUCKET_NAME
    )

    image_loader.upload_images(public_dir)

    print("MinIO Load finalizado com sucesso!", flush=True)


if __name__ == "__main__":
    main()
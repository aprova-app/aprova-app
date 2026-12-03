import mimetypes
import json
from pathlib import Path

from minio.error import S3Error


class ImageLoader:

    def __init__(self, client, bucket_name):
        self.client = client
        self.bucket_name = bucket_name

    def configure_bucket_readonly(self):
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"AWS": ["*"]},
                    "Action": ["s3:GetObject"],
                    "Resource": [
                        f"arn:aws:s3:::{self.bucket_name}/*"
                    ]
                }
            ]
        }

        self.client.set_bucket_policy(
            self.bucket_name,
            json.dumps(policy)
        )

        print(
            f"Bucket '{self.bucket_name}' configurado para leitura pública."
        )

    def upload_images(self, public_dir):

        public_dir = Path(public_dir)

        if not public_dir.exists():
            raise FileNotFoundError(
                f"Diretório não encontrado: {public_dir}"
            )

        self.configure_bucket_readonly()

        # Formatos que o navegador exibe em <img>. O seed referencia .bmp em algumas
        # alternativas e o placeholder broken-image.svg em alguns enunciados.
        extensions = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".svg"}

        images = [
            file
            for file in public_dir.rglob("*")
            if file.is_file() and file.suffix.lower() in extensions
        ]

        print(f"Imagens encontradas: {len(images)}")

        for image in images:
            self.upload_image(image, public_dir)

        print("Upload das imagens finalizado!")

    def upload_image(self, image_path, public_dir):

        object_name = image_path.relative_to(public_dir).as_posix()

        # Verifica se a imagem já existe no bucket
        try:
            self.client.stat_object(
                self.bucket_name,
                object_name
            )

            print(f"Imagem já existe. Pulando: {object_name}")
            return

        except S3Error as error:
            if error.code != "NoSuchKey":
                raise

        content_type, _ = mimetypes.guess_type(str(image_path))

        self.client.fput_object(
            bucket_name=self.bucket_name,
            object_name=object_name,
            file_path=str(image_path),
            content_type=content_type or "application/octet-stream"
        )

        print(f"Upload realizado: {object_name}")
from apps.usuarios.models import Usuario


def registrar_usuario(dados_validados: dict) -> Usuario:
    return Usuario.objects.create_user(
        nome=dados_validados["nome"],
        email=dados_validados["email"],
        password=dados_validados["password"],
    )

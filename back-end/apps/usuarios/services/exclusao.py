from django.db import connection, transaction
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.redacao.repositorio import mock_disponivel, obter_repositorio_redacao
from apps.usuarios.models import Usuario


@transaction.atomic
def excluir_conta(usuario_id, senha):
    usuario = Usuario.objects.select_for_update().filter(pk=usuario_id).first()
    if usuario is None:
        raise AuthenticationFailed("A conta não está mais disponível.")
    if not usuario.check_password(senha):
        raise ValidationError({"password": "Senha atual incorreta."})

    # As tabelas legadas nao possuem exclusao em cascata pelo ORM.
    with connection.cursor() as cursor:
        for tabela in ("t_desafio_diario", "t_resposta", "t_resultado_simulado"):
            cursor.execute(
                f"DELETE FROM {tabela} WHERE cd_usuario = %s OR cd_simulado IN "
                "(SELECT cd_simulado FROM t_simulado WHERE id_usuario = %s)",
                [usuario_id, usuario_id],
            )
        cursor.execute(
            "DELETE FROM t_simulado_questao WHERE cd_simulado IN "
            "(SELECT cd_simulado FROM t_simulado WHERE id_usuario = %s)", [usuario_id],
        )
        cursor.execute("DELETE FROM t_simulado WHERE id_usuario = %s", [usuario_id])
    OutstandingToken.objects.filter(user_id=usuario_id).delete()
    usuario.delete()
    if mock_disponivel():
        repositorio = obter_repositorio_redacao()
        transaction.on_commit(lambda: repositorio.excluir_respostas_usuario(usuario_id))

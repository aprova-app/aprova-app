import random

from rest_framework.exceptions import APIException, ValidationError

from .contratos import EstadoRedacao
from .repositorio import ConflitoDeVersao, mock_disponivel, obter_repositorio_redacao
from .serializers import SubmeterRedacaoSerializer, detalhe_resposta
from .servicos import ConflitoRedacao, ServicoRedacao


class RedacaoSimuladoIndisponivel(APIException):
    status_code = 409
    default_detail = "A redacao em memoria nao esta disponivel. Crie um novo simulado."


def exigir_repositorio():
    if not mock_disponivel():
        erro = APIException("Redacao nao habilitada neste ambiente.")
        erro.status_code = 503
        raise erro
    return obter_repositorio_redacao()


def criar_associada(simulado_id, usuario_id, original_id=None):
    repo = exigir_repositorio()
    anterior = repo.obter_por_simulado(original_id, usuario_id) if original_id else None
    if original_id and anterior is None:
        raise RedacaoSimuladoIndisponivel()
    temas = repo.listar_temas()
    if not temas:
        raise RedacaoSimuladoIndisponivel("Nenhum tema disponivel.")
    tema_id = anterior.topic_id if anterior else random.choice(temas).id
    return repo.criar_resposta(usuario_id, tema_id, simulado_id,
                               tentativa_anterior_id=anterior.id if anterior else None)


def dados_associada(simulado_id, usuario_id, parametros):
    if not parametros.get("include_essay"):
        return {"essay": None}
    repo = obter_repositorio_redacao() if mock_disponivel() else None
    resposta = repo.obter_por_simulado(simulado_id, usuario_id) if repo else None
    if resposta is None:
        return {"essay": None, "essay_error": "Redacao indisponivel: o mock pode ter sido reiniciado. Os resultados objetivos foram preservados."}
    return {"essay": detalhe_resposta(repo, resposta)}


def validar_envio(simulado_id, usuario_id, parametros, dados):
    if not parametros.get("include_essay"):
        if dados is not None:
            raise ValidationError({"essay": "Este simulado nao inclui redacao."})
        return None
    repo = exigir_repositorio()
    atual = repo.obter_por_simulado(simulado_id, usuario_id)
    if atual is None:
        raise RedacaoSimuladoIndisponivel()
    serializer = SubmeterRedacaoSerializer(data=dados if dados is not None else {})
    serializer.is_valid(raise_exception=True)
    if atual.status != EstadoRedacao.RASCUNHO or atual.version != serializer.validated_data["version"]:
        raise RedacaoSimuladoIndisponivel("Recarregue a redacao antes de finalizar.")
    return atual.id, serializer.validated_data


def enviar_associada(envio, simulado_id, usuario_id):
    if envio is None:
        return
    resposta_id, dados = envio
    try:
        ServicoRedacao(exigir_repositorio()).enviar(
            resposta_id, usuario_id, dados["text"], dados["version"], simulado_id=simulado_id,
        )
    except (ConflitoRedacao, ConflitoDeVersao) as erro:
        raise RedacaoSimuladoIndisponivel("Recarregue a redacao antes de finalizar.") from erro

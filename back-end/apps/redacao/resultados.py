from .contratos import AVISO_ANALISE, EstadoRedacao
from .repositorio import mock_disponivel, obter_repositorio_redacao
from .servicos import ConflitoRedacao


def pontos_redacao(usuario_id):
    # Com o recurso desligado, o saldo dos simulados segue funcionando sozinho.
    if not mock_disponivel():
        return 0
    return obter_repositorio_redacao().total_pontos(usuario_id)


def resultado_redacao(repo, resposta_id, usuario_id):
    resposta = repo.obter_resposta(resposta_id, usuario_id)
    if resposta.status != EstadoRedacao.CONCLUIDA or resposta.credited_at is None:
        raise ConflitoRedacao("O resultado da redacao ainda nao esta disponivel. Consulte o detalhe.")
    return resposta, AVISO_ANALISE

import random
from dataclasses import replace

from django.utils import timezone

from .contratos import EstadoRedacao
from .repositorio import ConflitoDeVersao, RegistroNaoEncontrado, RepositorioRedacao


VERSAO_CONSENTIMENTO = "gemini-tcc-v2"


class ConflitoRedacao(ValueError):
    pass


class ServicoRedacao:
    def __init__(self, repositorio: RepositorioRedacao):
        self.repo = repositorio

    def criar(self, usuario_id, tema_id=None):
        if tema_id is None:
            temas = self.repo.listar_temas()
            if not temas:
                raise RegistroNaoEncontrado("Nenhum tema disponivel.")
            tema_id = random.choice(temas).id
        return self.repo.criar_resposta(usuario_id, tema_id)

    def salvar(self, resposta_id, usuario_id, texto, versao):
        atual = self.repo.obter_resposta(resposta_id, usuario_id)
        if atual.status != EstadoRedacao.RASCUNHO:
            raise ConflitoRedacao("A redacao ja foi enviada. Use Refazer para escrever outro texto.")
        return self.repo.salvar_resposta(replace(atual, text=texto), versao)

    def enviar(self, resposta_id, usuario_id, texto, versao, *, simulado_id=None):
        atual = self.repo.obter_resposta(resposta_id, usuario_id)
        if atual.mock_exam_id is not None and atual.mock_exam_id != simulado_id:
            raise ConflitoRedacao("Finalize a redacao junto com o simulado associado.")
        if atual.status != EstadoRedacao.RASCUNHO:
            if atual.text == texto:
                return atual, False
            raise ConflitoRedacao("O texto ja foi enviado e nao pode ser substituido.")
        agora = timezone.now()
        pendente = replace(
            atual, text=texto, status=EstadoRedacao.PENDENTE,
            consent_at=agora, consent_version=VERSAO_CONSENTIMENTO, submitted_at=agora,
        )
        try:
            return self.repo.salvar_resposta(pendente, versao), True
        except ConflitoDeVersao:
            # Um segundo envio identico pode ter chegado enquanto o primeiro salvava.
            recente = self.repo.obter_resposta(resposta_id, usuario_id)
            if recente.status != EstadoRedacao.RASCUNHO and recente.text == texto:
                return recente, False
            raise

    def refazer(self, resposta_id, usuario_id):
        original = self.repo.obter_resposta(resposta_id, usuario_id)
        if original.mock_exam_id is not None:
            raise ConflitoRedacao("Use Refazer no simulado para criar a tentativa completa.")
        if original.status == EstadoRedacao.RASCUNHO:
            raise ConflitoRedacao("A redacao ainda e um rascunho. Continue editando a tentativa atual.")
        return self.repo.criar_resposta(usuario_id, original.topic_id, tentativa_anterior_id=original.id)

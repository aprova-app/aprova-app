from django.core.exceptions import ImproperlyConfigured
from rest_framework.exceptions import APIException, NotFound
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .repositorio import ConflitoDeVersao, RegistroNaoEncontrado, mock_disponivel, obter_repositorio_redacao
from .serializers import (
    CriarRedacaoSerializer, RefazerRedacaoSerializer, RespostaSerializer,
    SalvarRedacaoSerializer, SubmeterRedacaoSerializer, TemaSerializer,
    detalhe_resposta, resumo_resposta,
)
from .servicos import ConflitoRedacao, ServicoRedacao
from .gemini import FalhaAnalise, validar_configuracao
from .processamento import analisar
from .resultados import resultado_redacao


class RedacaoIndisponivel(APIException):
    status_code = 503
    default_detail = "Redacao indisponivel neste ambiente. O modo mock exige ativacao local."


class RedacaoAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        try:
            self.repo = obter_repositorio_redacao()
        except ImproperlyConfigured as erro:
            raise RedacaoIndisponivel() from erro
        self.servico = ServicoRedacao(self.repo)

    def handle_exception(self, exc):
        if isinstance(exc, FalhaAnalise):
            codigo = exc.codigo
            mensagens = {
                "AI_DISABLED": "Analise desativada ou configuracao incompleta no servidor.",
                "AI_MODEL_UNAVAILABLE": "O modelo configurado nao esta disponivel para este projeto no Gemini.",
                "AI_ACCESS_DENIED": "O Gemini recusou o acesso. Confira a chave e as permissoes do projeto.",
                "AI_REQUEST_REJECTED": "O Gemini recusou o formato da requisicao. Confira a integracao do servidor.",
                "AI_RATE_LIMIT": "Limite de uso do Gemini atingido. Aguarde antes de tentar novamente.",
                "USER_RATE_LIMIT": "Limite de solicitacoes atingido. Aguarde antes de tentar novamente.",
            }
            falha = APIException({"code": codigo, "detail": mensagens.get(codigo, "Analise indisponivel. Consulte o estado da redacao.")})
            falha.status_code = 429 if codigo in ("AI_RATE_LIMIT", "USER_RATE_LIMIT") else 503
            resposta = super().handle_exception(falha)
            resposta["Retry-After"] = str(exc.espera)
            return resposta
        if isinstance(exc, RegistroNaoEncontrado):
            exc = NotFound(str(exc))
        elif isinstance(exc, (ConflitoDeVersao, ConflitoRedacao)):
            conflito = APIException(str(exc))
            conflito.status_code = 409
            exc = conflito
        return super().handle_exception(exc)

    def detalhe(self, resposta):
        return detalhe_resposta(self.repo, resposta)


class EssayTopicListAPIView(RedacaoAPIView):
    def get(self, request):
        return Response(TemaSerializer(self.repo.listar_temas(), many=True).data)


class EssayOptionsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            validar_configuracao()
            ia_disponivel = True
        except FalhaAnalise:
            ia_disponivel = False
        disponivel = mock_disponivel()
        return Response({"available": disponivel, "ai_enabled": ia_disponivel,
                         "storage_mode": "mock" if disponivel else "disabled"})


class EssayListCreateAPIView(RedacaoAPIView):
    def get(self, request):
        paginador = LimitOffsetPagination()
        paginador.default_limit = 20
        paginador.max_limit = 100
        pagina = paginador.paginate_queryset(self.repo.listar_respostas(request.user.id), request, view=self)
        # A listagem nao inclui o texto; o detalhe recupera o rascunho por ID.
        itens = [resumo_resposta(RespostaSerializer(item).data) for item in pagina]
        return paginador.get_paginated_response(itens)

    def post(self, request):
        serializer = CriarRedacaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resposta = self.servico.criar(request.user.id, serializer.validated_data.get("topic_id"))
        return Response(self.detalhe(resposta), status=201)


class EssayDetailAPIView(RedacaoAPIView):
    def get(self, request, essay_id):
        return Response(self.detalhe(self.repo.obter_resposta(essay_id, request.user.id)))

    def patch(self, request, essay_id):
        serializer = SalvarRedacaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dados = serializer.validated_data
        resposta = self.servico.salvar(essay_id, request.user.id, dados["text"], dados["version"])
        return Response(self.detalhe(resposta))


class EssaySubmitAPIView(RedacaoAPIView):
    def post(self, request, essay_id):
        serializer = SubmeterRedacaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dados = serializer.validated_data
        resposta, enviado = self.servico.enviar(essay_id, request.user.id, dados["text"], dados["version"])
        return Response(self.detalhe(resposta), status=202 if enviado else 200)


class EssayRetakeAPIView(RedacaoAPIView):
    def post(self, request, essay_id):
        serializer = RefazerRedacaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resposta = self.servico.refazer(essay_id, request.user.id)
        return Response(self.detalhe(resposta), status=201)


class EssayAnalyzeAPIView(RedacaoAPIView):
    repetir = False

    def post(self, request, essay_id):
        serializer = RefazerRedacaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resposta = analisar(self.repo, essay_id, request.user.id, repetir=self.repetir)
        return Response(self.detalhe(resposta))


class EssayRetryAnalysisAPIView(EssayAnalyzeAPIView):
    repetir = True


class EssayResultAPIView(RedacaoAPIView):
    def get(self, request, essay_id):
        resposta, aviso = resultado_redacao(self.repo, essay_id, request.user.id)
        return Response({**self.detalhe(resposta), "analysis_notice": aviso})

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.usuarios.authentication import enforce_csrf
from apps.usuarios.serializers import RegistroSerializer, UsuarioSerializer
from apps.usuarios.throttles import RegistroRateThrottle


class RegistroView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegistroRateThrottle]

    def post(self, request):
        enforce_csrf(request)
        serializer = RegistroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = serializer.save()
        return Response(UsuarioSerializer(usuario).data, status=status.HTTP_201_CREATED)

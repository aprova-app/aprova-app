from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.enem.services.dashboard import consultar_dashboard


class DashboardAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        response = Response(consultar_dashboard(request.user.id))
        response['Cache-Control'] = 'no-store'
        return response

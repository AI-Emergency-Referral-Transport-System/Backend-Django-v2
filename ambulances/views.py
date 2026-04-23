from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer

from .models import Ambulance
from .serializers import AmbulanceSerializer, AmbulanceStatusUpdateSerializer
from common.permissions import RolePermission
from emergencies.models import Emergency


class AmbulanceListCreateAPIView(generics.ListCreateAPIView):
    queryset = Ambulance.objects.select_related("driver", "hospital")
    serializer_class = AmbulanceSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    allowed_roles = {"driver", "hospital_admin"}

    def get_queryset(self):
        #  Be able to filter available ambulances
        queryset = super().get_queryset()
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)
        return queryset


class DriverAcceptEmergencyAPIView(APIView):
    permission_classes = [IsAuthenticated, RolePermission]
    allowed_roles = {"driver"}

    @extend_schema(
        request=inline_serializer(name="DriverAcceptRequest", fields={}),
        responses={200: OpenApiResponse(description="Emergency accepted")},
    )
    def post(self, request, emergency_id):
        ambulance = Ambulance.objects.filter(driver=request.user).first()
        if ambulance is None:
            return Response({"detail": "No ambulance linked to this driver."}, status=status.HTTP_400_BAD_REQUEST)

        emergency = Emergency.objects.filter(id=emergency_id, assigned_ambulance__isnull=True).first()
        if emergency is None:
            return Response({"detail": "Emergency unavailable or already assigned."}, status=status.HTTP_400_BAD_REQUEST)

        emergency.assigned_ambulance = ambulance
        emergency.status = Emergency.Status.ACCEPTED
        emergency.set_flow_step(5)
        emergency.save(update_fields=["assigned_ambulance", "status", "flow_step", "updated_at"])
        ambulance.status = Ambulance.Status.EN_ROUTE
        ambulance.save(update_fields=["status", "updated_at"])
        return Response({"detail": "Emergency accepted."}, status=status.HTTP_200_OK)


class AmbulanceStatusUpdateAPIView(generics.UpdateAPIView):
    queryset = Ambulance.objects.select_related("driver", "hospital")
    serializer_class = AmbulanceStatusUpdateSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    allowed_roles = {"driver", "hospital_admin"}

    def get_queryset(self):
        qs = super().get_queryset()
        if getattr(self.request.user, "role", None) == "driver":
            return qs.filter(driver=self.request.user)
        return qs

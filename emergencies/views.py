from django.contrib.gis.geos import Point
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer

from common.permissions import RolePermission
from emergencies.models import Emergency
from emergencies.serializers import EmergencyDetailSerializer, EmergencyNotesUpdateSerializer, EmergencySelectHospitalSerializer, EmergencySerializer
from hospitals.models import Hospital


def _derive_priority(emergency_type: str, patient_description: str) -> str:
    text = f"{emergency_type} {patient_description}".lower()
    if any(k in text for k in ["cardiac", "stroke", "unconscious", "severe bleeding"]):
        return Emergency.Priority.CRITICAL
    if any(k in text for k in ["accident", "fracture", "pregnancy", "burn"]):
        return Emergency.Priority.HIGH
    if any(k in text for k in ["fever", "pain", "infection"]):
        return Emergency.Priority.MEDIUM
    return Emergency.Priority.LOW


class EmergencyListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = EmergencySerializer
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {"patient", "driver", "hospital_admin"}

    def get_queryset(self):
        user = self.request.user
        qs = Emergency.objects.select_related("patient", "assigned_ambulance", "selected_hospital")
        if getattr(user, "role", None) == "patient":
            return qs.filter(patient=user)
        return qs

    def perform_create(self, serializer):
        lat = self.request.data.get("lat")
        lng = self.request.data.get("lng")
        point = Point(float(lng), float(lat), srid=4326) if lat is not None and lng is not None else None

        emergency_type = serializer.validated_data.get("emergency_type", "")
        patient_description = serializer.validated_data.get("patient_description", "")
        priority = _derive_priority(emergency_type, patient_description)
        serializer.save(
            patient=self.request.user,
            patient_location=point,
            priority=priority,
            status=Emergency.Status.PENDING,
            flow_step=1,
        )


class EmergencyDetailAPIView(generics.RetrieveAPIView):
    serializer_class = EmergencyDetailSerializer
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {"patient", "driver", "hospital_admin"}

    def get_object(self):
        user = self.request.user
        qs = Emergency.objects.select_related("patient", "assigned_ambulance", "selected_hospital")
        if getattr(user, "role", None) == "patient":
            qs = qs.filter(patient=user)
        return get_object_or_404(qs, id=self.kwargs["pk"])


class EmergencySelectHospitalAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {"patient"}

    @extend_schema(
        request=EmergencySelectHospitalSerializer,
        responses={200: OpenApiResponse(description="Hospital selected")},
    )
    def post(self, request, pk):
        emergency = get_object_or_404(Emergency, id=pk, patient=request.user)
        serializer = EmergencySelectHospitalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        hospital = get_object_or_404(Hospital, id=serializer.validated_data["hospital_id"], is_available=True)
        emergency.selected_hospital = hospital
        emergency.set_flow_step(4)
        emergency.save(update_fields=["selected_hospital", "flow_step", "updated_at"])
        return Response({"detail": f"Hospital '{hospital.name}' selected."}, status=status.HTTP_200_OK)


class EmergencyCancelAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {"patient"}

    @extend_schema(
        request=inline_serializer(name="EmergencyCancelRequest", fields={}),
        responses={200: OpenApiResponse(description="Emergency cancelled")},
    )
    def post(self, request, pk):
        emergency = get_object_or_404(Emergency, id=pk, patient=request.user)
        if emergency.status in {Emergency.Status.DELIVERED, Emergency.Status.COMPLETED}:
            return Response({"detail": "Completed emergencies cannot be cancelled."}, status=status.HTTP_400_BAD_REQUEST)
        emergency.status = Emergency.Status.COMPLETED
        emergency.set_flow_step(10)
        emergency.save(update_fields=["status", "flow_step", "updated_at"])
        return Response({"detail": "Emergency cancelled."}, status=status.HTTP_200_OK)


class EmergencyNotesUpdateAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {"driver", "hospital_admin"}

    @extend_schema(
        request=EmergencyNotesUpdateSerializer,
        responses={200: EmergencyNotesUpdateSerializer},
    )
    def patch(self, request, pk):
        emergency = get_object_or_404(Emergency, id=pk)
        serializer = EmergencyNotesUpdateSerializer(emergency, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

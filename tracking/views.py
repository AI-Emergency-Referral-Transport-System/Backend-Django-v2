from django.contrib.gis.geos import Point
from django.shortcuts import get_object_or_404
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer

from accounts.models import User
from accounts.permissions import RolePermission
from ambulances.models import Ambulance
from emergencies.models import Emergency
from tracking.models import Location_Track
from tracking.serializers import LocationTrackSerializer
from tracking.services import TrackingService


class CreateEmergencyAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {User.Role.PATIENT}

    @extend_schema(
        request=inline_serializer(
            name="CreateEmergencyRequest",
            fields={
                "emergency_type": serializers.CharField(max_length=64),
                "patient_location": inline_serializer(
                    name="PatientLocationRequest",
                    fields={
                        "latitude": serializers.FloatField(),
                        "longitude": serializers.FloatField(),
                    },
                ),
                "description": serializers.CharField(required=False, allow_blank=True),
            },
        ),
        responses={201: OpenApiResponse(description="Emergency created")},
    )
    def post(self, request):
        request_serializer = inline_serializer(
            name="CreateEmergencyRequestValidator",
            fields={
                "emergency_type": serializers.CharField(max_length=64),
                "patient_location": inline_serializer(
                    name="PatientLocationValidator",
                    fields={
                        "latitude": serializers.FloatField(),
                        "longitude": serializers.FloatField(),
                    },
                ),
                "description": serializers.CharField(required=False, allow_blank=True),
            },
        )(data=request.data)
        request_serializer.is_valid(raise_exception=True)

        validated = request_serializer.validated_data
        patient_location = validated["patient_location"]
        point = Point(float(patient_location["longitude"]), float(patient_location["latitude"]), srid=4326)

        emergency = Emergency.objects.create(
            patient=request.user,
            emergency_type=validated["emergency_type"],
            patient_description=validated.get("description", ""),
            patient_location=point,
            status=Emergency.Status.PENDING,
            flow_step=1,
        )

        return Response(
            {
                "emergency_id": str(emergency.id),
                "status": emergency.status,
                "flow_step": emergency.flow_step,
            },
            status=status.HTTP_201_CREATED,
        )


class AcceptEmergencyAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {User.Role.DRIVER}

    @extend_schema(
        request=inline_serializer(name="TrackingAcceptRequest", fields={}),
        responses={200: OpenApiResponse(description="Emergency accepted by driver")},
    )
    def post(self, request, ambulance_id, emergency_id):
        ambulance = get_object_or_404(Ambulance, id=ambulance_id, driver=request.user)
        emergency = get_object_or_404(Emergency, id=emergency_id)
        if emergency.assigned_ambulance is not None:
            return Response(
                {"detail": "Emergency already assigned.", "emergency_id": str(emergency.id)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        emergency.assigned_ambulance = ambulance
        emergency.status = Emergency.Status.ACCEPTED
        emergency.set_flow_step(7)
        emergency.save(update_fields=["assigned_ambulance", "status", "flow_step", "updated_at"])
        ambulance.status = Ambulance.Status.EN_ROUTE
        ambulance.save(update_fields=["status", "updated_at"])
        return Response(
            {
                "detail": "Emergency accepted by driver.",
                "emergency_id": str(emergency.id),
                "ambulance_id": str(ambulance.id),
                "status": emergency.status,
                "flow_step": emergency.flow_step,
            },
            status=status.HTTP_200_OK,
        )


class TrackLocationAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {User.Role.DRIVER}

    @extend_schema(
        request=inline_serializer(
            name="TrackLocationRequest",
            fields={
                "lat": serializers.FloatField(),
                "lng": serializers.FloatField(),
            },
        ),
        responses={201: LocationTrackSerializer},
    )
    def post(self, request, emergency_id):
        lat = request.data.get("lat")
        lng = request.data.get("lng")
        if lat is None or lng is None:
            return Response({"detail": "lat and lng are required."}, status=status.HTTP_400_BAD_REQUEST)

        emergency = get_object_or_404(Emergency, id=emergency_id)
        if emergency.assigned_ambulance is None or emergency.assigned_ambulance.driver_id != request.user.id:
            return Response({"detail": "You are not assigned to this emergency."}, status=status.HTTP_403_FORBIDDEN)

        point = Point(float(lng), float(lat), srid=4326)
        emergency.assigned_ambulance.current_location = point
        emergency.assigned_ambulance.save(update_fields=["current_location", "last_location_update", "updated_at"])

        location_track = Location_Track.objects.create(
            emergency=emergency,
            ambulance=emergency.assigned_ambulance,
            coordinates=point,
        )
        emergency_eta_minutes = emergency.eta_minutes

        if emergency.selected_hospital and emergency.selected_hospital.location:
            service = TrackingService()
            eta = service.estimate_eta_minutes(
                start_lat=float(lat),
                start_lon=float(lng),
                end_lat=emergency.selected_hospital.location.y,
                end_lon=emergency.selected_hospital.location.x,
            )
            emergency.eta_minutes = eta
            emergency.set_flow_step(8)
            emergency.save(update_fields=["eta_minutes", "flow_step", "updated_at"])
            emergency_eta_minutes = eta

        serializer = LocationTrackSerializer(location_track)
        return Response(
            {
                "detail": "Location tracked successfully.",
                "emergency_id": str(emergency.id),
                "flow_step": emergency.flow_step,
                "eta_minutes": emergency_eta_minutes,
                "location_track": serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )


class PickupPatientAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {User.Role.DRIVER}

    @extend_schema(
        request=inline_serializer(name="PickupPatientRequest", fields={}),
        responses={200: OpenApiResponse(description="Patient picked up")},
    )
    def post(self, request, emergency_id):
        emergency = get_object_or_404(Emergency, id=emergency_id)
        if emergency.assigned_ambulance is None or emergency.assigned_ambulance.driver_id != request.user.id:
            return Response({"detail": "Unauthorized action."}, status=status.HTTP_403_FORBIDDEN)
        emergency.status = Emergency.Status.RETRIEVED
        emergency.set_flow_step(9)
        emergency.save(update_fields=["status", "flow_step", "updated_at"])
        return Response(
            {
                "detail": "Patient picked up.",
                "emergency_id": str(emergency.id),
                "status": emergency.status,
                "flow_step": emergency.flow_step,
            },
            status=status.HTTP_200_OK,
        )


class CompleteMissionAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {User.Role.DRIVER}

    @extend_schema(
        request=inline_serializer(name="CompleteMissionRequest", fields={}),
        responses={200: OpenApiResponse(description="Patient delivered to hospital")},
    )
    def post(self, request, emergency_id):
        emergency = get_object_or_404(Emergency, id=emergency_id)
        if emergency.assigned_ambulance is None or emergency.assigned_ambulance.driver_id != request.user.id:
            return Response({"detail": "Unauthorized action."}, status=status.HTTP_403_FORBIDDEN)
        emergency.status = Emergency.Status.DELIVERED
        emergency.set_flow_step(9)
        emergency.save(update_fields=["status", "flow_step", "updated_at"])
        emergency.assigned_ambulance.status = Ambulance.Status.AVAILABLE
        emergency.assigned_ambulance.save(update_fields=["status", "updated_at"])
        return Response(
            {
                "detail": "Patient delivered to hospital.",
                "emergency_id": str(emergency.id),
                "status": emergency.status,
                "flow_step": emergency.flow_step,
            },
            status=status.HTTP_200_OK,
        )
        
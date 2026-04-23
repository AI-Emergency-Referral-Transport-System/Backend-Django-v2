from django.urls import path
from .views import (
    AcceptEmergencyAPIView,
    CompleteMissionAPIView,
    CreateEmergencyAPIView,
    PickupPatientAPIView,
    TrackLocationAPIView,
)

app_name = 'tracking'
urlpatterns = [
    path("create-emergency/", CreateEmergencyAPIView.as_view(), name="create_emergency"),
    path("accept-emergency/<uuid:ambulance_id>/<uuid:emergency_id>/", AcceptEmergencyAPIView.as_view(), name="accept_emergency"),
    path("track/<uuid:emergency_id>/", TrackLocationAPIView.as_view(), name="track_location"),
    path("pickup-patient/<uuid:emergency_id>/", PickupPatientAPIView.as_view(), name="pickup_patient"),
    path("complete-mission/<uuid:emergency_id>/", CompleteMissionAPIView.as_view(), name="complete_mission"),
]

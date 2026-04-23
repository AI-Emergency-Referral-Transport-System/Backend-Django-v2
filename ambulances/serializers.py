from rest_framework import serializers
from rest_framework_gis.fields import GeometryField
from .models import Ambulance

class AmbulanceSerializer(serializers.ModelSerializer):
    # We include nested fields so Flutter doesn't have to make extra API calls
    driver_name = serializers.ReadOnlyField(source="driver.profile.full_name")
    hospital_name = serializers.ReadOnlyField(source="hospital.name")
    current_location = GeometryField()

    class Meta:
        model = Ambulance
        fields = (
            "id",
            "plate_number",  
            "driver",
            "driver_name",   # Helper for Flutter UI
            "hospital",
            "hospital_name", # Helper for Flutter UI
            "status",
            "current_location", # Required for Real-time tracking
            "last_location_update",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at", "driver_name", "hospital_name")

class AmbulanceStatusUpdateSerializer(serializers.ModelSerializer):
    """
    Specific serializer for the Driver App to change status 
    """
    current_location = GeometryField(required=False)

    class Meta:
        model = Ambulance
        fields = ("status", "current_location")


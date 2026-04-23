from rest_framework import serializers
from rest_framework_gis.fields import GeometryField
from tracking.models import Location_Track


class LocationTrackSerializer(serializers.ModelSerializer):
    coordinates = GeometryField()

    class Meta:
        model = Location_Track
        fields = ("id", "emergency", "ambulance", "coordinates", "timestamp")
        read_only_fields = ("id", "timestamp")
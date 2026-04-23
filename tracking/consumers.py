import json
import uuid
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.gis.geos import Point
from .models import Location_Track
from ambulances.models import Ambulance
from emergencies.models import Emergency

class AmbulanceTrackingConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        self.emergency_id = self.scope["url_route"]["kwargs"]["emergency_id"]
        self.room_group_name = f"emergency_{self.emergency_id}"

        if self.user.is_anonymous:
            await self.close()
            return

        allowed = await self._is_allowed_tracking_user()
        if not allowed:
            await self.close()
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        if not await self._can_publish_tracking_updates():
            await self.close()
            return

        data = json.loads(text_data)
        lat = data.get("lat")
        lon = data.get("lon")
        heading = data.get("heading", 0)
        await self.update_ambulance_location(lat, lon)

        if lat and lon:
            await self.record_movement(lat, lon)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "ambulance_location_update",
                    "lat": lat,
                    "lon": lon,
                    "heading": heading,
                },
            )

    @database_sync_to_async
    def update_ambulance_location(self, lat, lon):
        new_point = Point(lon, lat, srid=4326)
        Ambulance.objects.filter(driver=self.user).update(current_location=new_point)

    async def ambulance_location_update(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "lat": event["lat"],
                    "lon": event["lon"],
                    "heading": event["heading"],
                }
            )
        )

    @database_sync_to_async
    def record_movement(self, lat, lon):
        try:
            emergency = Emergency.objects.get(id=self.emergency_id)
            pnt = Point(float(lon), float(lat), srid=4326)
            if emergency.assigned_ambulance_id is None:
                return
            Location_Track.objects.create(
                emergency=emergency,
                ambulance_id=emergency.assigned_ambulance_id,
                coordinates=pnt
            )
        except Exception:
            pass

    @database_sync_to_async
    def _is_allowed_tracking_user(self):
        try:
            emergency = Emergency.objects.get(id=self.emergency_id)
        except Emergency.DoesNotExist:
            return False
        user_role = getattr(self.user, "role", None)
        if user_role == "patient":
            return emergency.patient_id == self.user.id
        if user_role == "driver":
            return (
                emergency.assigned_ambulance_id is not None
                and emergency.assigned_ambulance.driver_id == self.user.id
            )
        return False

    @database_sync_to_async
    def _can_publish_tracking_updates(self):
        try:
            emergency = Emergency.objects.get(id=self.emergency_id)
        except Emergency.DoesNotExist:
            return False
        return (
            getattr(self.user, "role", None) == "driver"
            and emergency.assigned_ambulance_id is not None
            and emergency.assigned_ambulance.driver_id == self.user.id
        )

class DispatchConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        self.ambulance_id = self.scope["url_route"]["kwargs"]["ambulance_id"]
        self.personal_group = f"ambulance_driver_{self.ambulance_id}"

        if self.user.is_anonymous:
            await self.close()
            return
        if not await self._is_allowed_dispatch_user():
            await self.close()
            return

        await self.channel_layer.group_add(self.personal_group, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.personal_group, 
            self.channel_name
        )
    
    async def new_emergency_alert(self, event):
        await self.send(text_data=json.dumps(event["data"]))

    @database_sync_to_async
    def _is_allowed_dispatch_user(self):
        if getattr(self.user, "role", None) != "driver":
            return False
        return Ambulance.objects.filter(id=self.ambulance_id, driver=self.user).exists()

class HospitalNotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        self.hospital_id = self.scope["url_route"]["kwargs"]["hospital_id"]

        if self.user.is_anonymous:
            await self.close()
            return

        try:
            uuid.UUID(str(self.hospital_id))
            if not await self._is_allowed_hospital_user():
                await self.close()
                return
            self.group_name = f"hospital_{self.hospital_id}"
            await self.channel_layer.group_add(self.group_name, self.channel_name)
            await self.accept()
        except ValueError:
            await self.close()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def new_emergency_alert(self, event):
        """
        Receives notification from the backend when a patient is assigned.
        """
        await self.send(text_data=json.dumps({
            "type": "NEW_EMERGENCY",
            "emergency_id": event["emergency_id"],
            "patient_name": event["patient_name"],
            "eta": event.get("eta", "Calculating...")
        }))

    @database_sync_to_async
    def _is_allowed_hospital_user(self):
        if getattr(self.user, "role", None) != "hospital_admin":
            return False
        from hospitals.models import Hospital

        return Hospital.objects.filter(id=self.hospital_id, admin=self.user).exists()



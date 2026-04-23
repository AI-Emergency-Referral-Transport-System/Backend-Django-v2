from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser
from django.contrib.gis.geos import Point
from django.test import TransactionTestCase, override_settings

from accounts.models import User
from ambulances.models import Ambulance
from config.asgi import application
from emergencies.models import Emergency
from hospitals.models import Hospital


@override_settings(
    CHANNEL_LAYERS={
        "default": {"BACKEND": "channels.layers.InMemoryChannelLayer"},
    }
)
class TrackingWebSocketSecurityTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.patient = User.objects.create_user(phone_number="+251900000111", role=User.Role.PATIENT, is_verified=True)
        self.driver = User.objects.create_user(phone_number="+251900000112", role=User.Role.DRIVER, is_verified=True)
        self.other_driver = User.objects.create_user(phone_number="+251900000113", role=User.Role.DRIVER, is_verified=True)
        self.hospital_admin = User.objects.create_user(
            phone_number="+251900000114",
            role=User.Role.HOSPITAL_ADMIN,
            is_verified=True,
        )
        hospital = Hospital.objects.create(
            name="WS Test Hospital",
            phone="+251900000999",
            admin=self.hospital_admin,
            location=Point(38.76, 9.00, srid=4326),
            available_beds=10,
            available_icu_beds=2,
            oxygen_level=Hospital.OxygenLevel.HIGH,
            is_available=True,
        )
        ambulance = Ambulance.objects.create(
            plate_number="WS-001",
            driver=self.driver,
            hospital=hospital,
            current_location=Point(38.75, 8.99, srid=4326),
            status=Ambulance.Status.EN_ROUTE,
        )
        self.emergency = Emergency.objects.create(
            patient=self.patient,
            assigned_ambulance=ambulance,
            selected_hospital=hospital,
            emergency_type="accident",
            status=Emergency.Status.ACCEPTED,
            patient_location=Point(38.752, 8.992, srid=4326),
        )

    def test_tracking_socket_rejects_anonymous_user(self):
        communicator = WebsocketCommunicator(application, f"/ws/tracking/{self.emergency.id}/")
        communicator.scope["user"] = AnonymousUser()
        connected, _ = async_to_sync(communicator.connect)()
        self.assertFalse(connected)
        if connected:
            async_to_sync(communicator.disconnect)()

    def test_tracking_socket_rejects_unrelated_driver(self):
        communicator = WebsocketCommunicator(application, f"/ws/tracking/{self.emergency.id}/")
        communicator.scope["user"] = self.other_driver
        connected, _ = async_to_sync(communicator.connect)()
        self.assertFalse(connected)
        if connected:
            async_to_sync(communicator.disconnect)()

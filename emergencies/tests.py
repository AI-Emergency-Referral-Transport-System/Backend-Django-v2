from django.contrib.gis.geos import Point
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from ambulances.models import Ambulance
from emergencies.models import Emergency
from hospitals.models import Hospital
from tracking.services import TrackingService


class EmergencyLifecycleAPITestCase(APITestCase):
    def setUp(self):
        self.patient = User.objects.create_user(
            phone_number="+251900000001",
            role=User.Role.PATIENT,
            is_verified=True,
        )
        self.driver = User.objects.create_user(
            phone_number="+251900000002",
            role=User.Role.DRIVER,
            is_verified=True,
        )
        self.hospital_admin = User.objects.create_user(
            phone_number="+251900000003",
            role=User.Role.HOSPITAL_ADMIN,
            is_verified=True,
        )
        self.hospital = Hospital.objects.create(
            name="St. Raphael",
            phone="+251111111111",
            admin=self.hospital_admin,
            location=Point(38.7636, 9.0054, srid=4326),
            available_beds=20,
            available_icu_beds=8,
            oxygen_level=Hospital.OxygenLevel.HIGH,
            is_available=True,
        )
        self.ambulance = Ambulance.objects.create(
            plate_number="AA-12345",
            driver=self.driver,
            hospital=self.hospital,
            current_location=Point(38.7500, 8.9900, srid=4326),
            status=Ambulance.Status.AVAILABLE,
        )

    def test_full_emergency_lifecycle_with_ai_and_eta(self):
        self.client.force_authenticate(user=self.patient)
        create_res = self.client.post(
            "/api/v1/emergencies/",
            {
                "emergency_type": "stroke",
                "patient_description": "Patient is unconscious with severe bleeding",
                "lat": 8.9920,
                "lng": 38.7520,
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        emergency_id = create_res.data["id"]

        emergency = Emergency.objects.get(id=emergency_id)
        self.assertEqual(emergency.priority, Emergency.Priority.CRITICAL)
        self.assertEqual(emergency.flow_step, 1)

        select_hospital_res = self.client.post(
            f"/api/v1/emergencies/{emergency_id}/select-hospital/",
            {"hospital_id": str(self.hospital.id)},
            format="json",
        )
        self.assertEqual(select_hospital_res.status_code, status.HTTP_200_OK)

        analyze_res = self.client.post(
            "/api/v1/ai/analyze/",
            {
                "emergency": str(emergency_id),
                "prompt": "Assess urgency and care preparation steps",
            },
            format="json",
        )
        self.assertEqual(analyze_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(analyze_res.data["analysis"]["status"], "placeholder")
        self.assertEqual(analyze_res.data["assistant_message"]["role"], "assistant")

        self.client.force_authenticate(user=self.driver)
        accept_res = self.client.post(
            f"/api/v1/tracking/accept-emergency/{self.ambulance.id}/{emergency_id}/",
            {},
            format="json",
        )
        self.assertEqual(accept_res.status_code, status.HTTP_200_OK)

        driver_lat = 8.9960
        driver_lng = 38.7570
        track_res = self.client.post(
            f"/api/v1/tracking/track/{emergency_id}/",
            {"lat": driver_lat, "lng": driver_lng},
            format="json",
        )
        self.assertEqual(track_res.status_code, status.HTTP_201_CREATED)

        emergency.refresh_from_db()
        self.assertIsNotNone(emergency.eta_minutes)
        self.assertGreater(emergency.eta_minutes, 0)
        self.assertEqual(emergency.flow_step, 8)

        expected_eta = TrackingService().estimate_eta_minutes(
            start_lat=driver_lat,
            start_lon=driver_lng,
            end_lat=self.hospital.location.y,
            end_lon=self.hospital.location.x,
        )
        self.assertEqual(emergency.eta_minutes, expected_eta)

    def test_hospital_reject_approve_and_final_completion_transition(self):
        self.client.force_authenticate(user=self.patient)
        create_res = self.client.post(
            "/api/v1/emergencies/",
            {
                "emergency_type": "accident",
                "patient_description": "Road accident with heavy pain",
                "lat": 8.9910,
                "lng": 38.7510,
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        emergency_id = create_res.data["id"]

        first_select = self.client.post(
            f"/api/v1/emergencies/{emergency_id}/select-hospital/",
            {"hospital_id": str(self.hospital.id)},
            format="json",
        )
        self.assertEqual(first_select.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.hospital_admin)
        reject_res = self.client.post(
            f"/api/v1/hospitals/reject/{emergency_id}/",
            {},
            format="json",
        )
        self.assertEqual(reject_res.status_code, status.HTTP_200_OK)

        emergency = Emergency.objects.get(id=emergency_id)
        self.assertIsNone(emergency.selected_hospital)
        self.assertEqual(emergency.flow_step, 3)

        self.client.force_authenticate(user=self.patient)
        second_select = self.client.post(
            f"/api/v1/emergencies/{emergency_id}/select-hospital/",
            {"hospital_id": str(self.hospital.id)},
            format="json",
        )
        self.assertEqual(second_select.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.hospital_admin)
        approve_res = self.client.post(
            f"/api/v1/hospitals/approve/{emergency_id}/",
            {},
            format="json",
        )
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)

        emergency.refresh_from_db()
        self.assertEqual(emergency.flow_step, 6)

        self.client.force_authenticate(user=self.driver)
        accept_res = self.client.post(
            f"/api/v1/tracking/accept-emergency/{self.ambulance.id}/{emergency_id}/",
            {},
            format="json",
        )
        self.assertEqual(accept_res.status_code, status.HTTP_200_OK)

        delivered_res = self.client.post(
            f"/api/v1/tracking/complete-mission/{emergency_id}/",
            {},
            format="json",
        )
        self.assertEqual(delivered_res.status_code, status.HTTP_200_OK)

        emergency.refresh_from_db()
        self.assertEqual(emergency.status, Emergency.Status.DELIVERED)
        self.assertEqual(emergency.flow_step, 9)

        self.client.force_authenticate(user=self.hospital_admin)
        arrived_res = self.client.post(
            f"/api/v1/hospitals/arrived/{emergency_id}/",
            {},
            format="json",
        )
        self.assertEqual(arrived_res.status_code, status.HTTP_200_OK)

        emergency.refresh_from_db()
        self.assertEqual(emergency.status, Emergency.Status.COMPLETED)
        self.assertEqual(emergency.flow_step, 10)
        self.assertIsNotNone(emergency.completed_at)

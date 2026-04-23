from django.contrib.gis.geos import Point
from django.core.management.base import BaseCommand

from accounts.models import User
from ambulances.models import Ambulance
from hospitals.models import Hospital


class Command(BaseCommand):
    help = "Seed Addis Ababa hospitals and test ambulances."

    def handle(self, *args, **options):
        hospitals_data = [
            {
                "name": "Tikur Anbessa Specialized Hospital",
                "phone": "+251-11-551-7068",
                "location": Point(38.7369, 9.0367, srid=4326),  # Mexico
                "available_beds": 35,
                "available_icu_beds": 8,
                "oxygen_level": Hospital.OxygenLevel.HIGH,
                "has_cardiology": True,
                "has_trauma": True,
                "is_available": True,
            },
            {
                "name": "St. Paul's Hospital Millennium Medical College",
                "phone": "+251-11-275-8181",
                "location": Point(38.7462, 9.0415, srid=4326),  # Gulele/Sar Bet
                "available_beds": 28,
                "available_icu_beds": 6,
                "oxygen_level": Hospital.OxygenLevel.HIGH,
                "has_cardiology": True,
                "has_trauma": True,
                "is_available": True,
            },
            {
                "name": "Landmark General Hospital",
                "phone": "+251-11-667-8900",
                "location": Point(38.7906, 8.9978, srid=4326),  # Bole
                "available_beds": 20,
                "available_icu_beds": 4,
                "oxygen_level": Hospital.OxygenLevel.MEDIUM,
                "has_cardiology": True,
                "has_trauma": False,
                "is_available": True,
            },
            {
                "name": "Hayat Hospital",
                "phone": "+251-11-647-8282",
                "location": Point(38.8064, 8.9801, srid=4326),  # Around Hayat/Goro
                "available_beds": 16,
                "available_icu_beds": 3,
                "oxygen_level": Hospital.OxygenLevel.MEDIUM,
                "has_cardiology": False,
                "has_trauma": True,
                "is_available": True,
            },
            {
                "name": "Myungsung Christian Medical Center",
                "phone": "+251-11-639-3031",
                "location": Point(38.7577, 9.0606, srid=4326),  # Piazza area
                "available_beds": 22,
                "available_icu_beds": 5,
                "oxygen_level": Hospital.OxygenLevel.LOW,
                "has_cardiology": True,
                "has_trauma": False,
                "is_available": True,
            },
        ]

        created_hospitals = []
        for hospital_data in hospitals_data:
            hospital, _ = Hospital.objects.update_or_create(
                name=hospital_data["name"],
                defaults={
                    "phone": hospital_data["phone"],
                    "location": hospital_data["location"],
                    "available_beds": hospital_data["available_beds"],
                    "available_icu_beds": hospital_data["available_icu_beds"],
                    "oxygen_level": hospital_data["oxygen_level"],
                    "has_cardiology": hospital_data["has_cardiology"],
                    "has_trauma": hospital_data["has_trauma"],
                    "is_available": hospital_data["is_available"],
                },
            )
            created_hospitals.append(hospital)
            self.stdout.write(self.style.SUCCESS(f"Seeded hospital: {hospital.name}"))

        ambulance_seed_data = [
            {
                "phone_number": "+251900000101",
                "email": "driver1@example.com",
                "plate_number": "AA-10001",
                "hospital": created_hospitals[0],
                "current_location": created_hospitals[0].location,
            },
            {
                "phone_number": "+251900000102",
                "email": "driver2@example.com",
                "plate_number": "AA-10002",
                "hospital": created_hospitals[2],
                "current_location": created_hospitals[2].location,
            },
        ]

        for data in ambulance_seed_data:
            driver, _ = User.objects.update_or_create(
                phone_number=data["phone_number"],
                defaults={
                    "email": data["email"],
                    "role": User.Role.DRIVER,
                    "is_verified": True,
                },
            )

            ambulance, _ = Ambulance.objects.update_or_create(
                plate_number=data["plate_number"],
                defaults={
                    "driver": driver,
                    "hospital": data["hospital"],
                    "current_location": data["current_location"],
                    "status": Ambulance.Status.AVAILABLE,
                },
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"Seeded ambulance: {ambulance.plate_number} -> {ambulance.hospital.name}"
                )
            )

        self.stdout.write(self.style.SUCCESS("Hospital and ambulance seed completed."))

# Accounts Profiles

This module currently focuses on the account profile domain only.

Authentication is intentionally disabled in the active routing for now, and the profile structure is prepared for:

- `patient`
- `driver`
- `hospital_admin`

## Scope

The profile layer covers:

- shared user identity fields
- shared profile fields for every role
- driver-specific registration and operational fields
- hospital-specific registration fields
- authorization state derived from role-specific approval

## Model Structure

### User

Shared account record.

Core fields:

- `id`
- `phone_number`
- `email`
- `role`
- `is_verified`
- `is_active`
- `date_joined`

Authorization helpers:

- `get_authorization_status()`
- `is_authorization_completed()`

Meaning:

- `patient`
  - authorization is treated as complete after account verification
- `driver`
  - authorization depends on `driver_profile.verification_status`
- `hospital_admin`
  - authorization depends on `hospital_profile.registration_status`

### Profile

Shared profile fields for every account.

Fields:

- `id`
- `user`
- `full_name`
- `emergency_contact`
- `blood_type`
- `location`

### DriverProfile

Driver-only fields returned in the nested `driver_profile` section.

Fields:

- `id`
- `name`
- `email`
- `phone`
- `plate_number`
- `vehicle_type`
- `availability`
- `has_oxygen`
- `has_defibrillator`
- `verification_status`

`availability` values:

- `online`
- `offline`

`verification_status` values:

- `pending`
- `approved`
- `rejected`

### HospitalProfile

Hospital-admin-only fields returned in the nested `hospital_profile` section.

Fields:

- `id`
- `hospital_name`
- `address`
- `email`
- `phone`
- `available_beds`
- `icu_available`
- `oxygen_level`
- `services`
- `registration_status`

`oxygen_level` values:

- `high`
- `medium`
- `low`
- `critical`

`registration_status` values:

- `pending`
- `approved`
- `rejected`

## API Shape

The active endpoint right now is:

- `GET /api/v1/auth/profile/`
- `PATCH /api/v1/auth/profile/`

This endpoint expects an authenticated user and returns a shared profile plus the role-specific nested section.
The OTP and token routes are not active in this profile-first phase.

### Patient Response

```json
{
  "id": "profile_uuid",
  "user": {
    "id": "user_uuid",
    "phone_number": "+251900000001",
    "email": "",
    "role": "patient",
    "is_verified": true,
    "authorization_status": "approved",
    "authorization_completed": true
  },
  "full_name": "Patient Name",
  "emergency_contact": "+251900000002",
  "blood_type": "O+",
  "location": "Addis Ababa",
  "driver_profile": null,
  "hospital_profile": null,
  "updated_at": "2026-04-18T10:00:00Z"
}
```

### Driver Response

```json
{
  "id": "profile_uuid",
  "user": {
    "id": "user_uuid",
    "phone_number": "+251900000010",
    "email": "",
    "role": "driver",
    "is_verified": true,
    "authorization_status": "pending",
    "authorization_completed": false
  },
  "full_name": "Driver Name",
  "emergency_contact": "+251900000011",
  "blood_type": "A+",
  "location": "Addis Ababa",
  "driver_profile": {
    "id": "driver_profile_uuid",
    "name": "Driver Name",
    "email": "driver@example.com",
    "phone": "+251900000010",
    "plate_number": "AA-12345",
    "vehicle_type": "Ambulance Van",
    "availability": "online",
    "has_oxygen": true,
    "has_defibrillator": true,
    "verification_status": "pending",
    "updated_at": "2026-04-18T10:00:00Z"
  },
  "hospital_profile": null,
  "updated_at": "2026-04-18T10:00:00Z"
}
```

### Hospital Admin Response

```json
{
  "id": "profile_uuid",
  "user": {
    "id": "user_uuid",
    "phone_number": "+251900000020",
    "email": "",
    "role": "hospital_admin",
    "is_verified": true,
    "authorization_status": "pending",
    "authorization_completed": false
  },
  "full_name": "Hospital Admin",
  "emergency_contact": "+251900000021",
  "blood_type": "",
  "location": "Bole",
  "driver_profile": null,
  "hospital_profile": {
    "id": "hospital_profile_uuid",
    "hospital_name": "St. Gabriel Hospital",
    "address": "Bole Road, Addis Ababa",
    "email": "hospital@example.com",
    "phone": "+251900000020",
    "available_beds": 12,
    "icu_available": true,
    "oxygen_level": "high",
    "services": ["trauma", "cardiology"],
    "registration_status": "pending",
    "updated_at": "2026-04-18T10:00:00Z"
  },
  "updated_at": "2026-04-18T10:00:00Z"
}
```

## Update Payloads

### Shared fields for every role

- `full_name`
- `emergency_contact`
- `blood_type`
- `location`

### Driver update payload

```json
{
  "full_name": "Driver Name",
  "emergency_contact": "+251900000011",
  "blood_type": "A+",
  "location": "Addis Ababa",
  "driver_profile": {
    "plate_number": "AA-12345",
    "vehicle_type": "Ambulance Van",
    "availability": "online",
    "has_oxygen": true,
    "has_defibrillator": true
  }
}
```

### Hospital admin update payload

```json
{
  "full_name": "Hospital Admin",
  "emergency_contact": "+251900000021",
  "location": "Bole",
  "hospital_profile": {
    "hospital_name": "St. Gabriel Hospital",
    "address": "Bole Road, Addis Ababa",
    "available_beds": 12,
    "icu_available": true,
    "oxygen_level": "high",
    "services": ["trauma", "cardiology"]
  }
}
```

### Patient update payload

```json
{
  "full_name": "Patient Name",
  "emergency_contact": "+251900000002",
  "blood_type": "O+",
  "location": "Addis Ababa"
}
```

Patients must not send:

- `driver_profile`
- `hospital_profile`

Drivers must not send:

- `hospital_profile`

Hospital admins must not send:

- `driver_profile`

## Workflow

### Patient profile workflow

1. The account exists and is authenticated.
2. The patient opens the profile endpoint.
3. The shared profile is created if missing.
4. The patient updates only shared profile fields.

### Driver profile workflow

1. A driver account exists with `role=driver`.
2. The shared profile and `DriverProfile` are created if missing.
3. The driver fills in vehicle and equipment information.
4. Operations or admin review the driver profile.
5. Authorization becomes complete only when `verification_status` is `approved`.

### Hospital admin workflow

1. A hospital admin account exists with `role=hospital_admin`.
2. The shared profile and `HospitalProfile` are created if missing.
3. The hospital admin fills in hospital registration details.
4. Operations or admin review the hospital registration.
5. Authorization becomes complete only when `registration_status` is `approved`.

## Code Layout

Profile-specific code now lives in:

- `accounts/profiles/services.py`
- `accounts/profiles/serializers.py`
- `accounts/profiles/views.py`

This keeps the profile domain separate from the authentication flow that can be implemented or updated later.

# Flutter Integration Guide

## Base URLs

- REST base: `http://localhost:8000/api/v1/`
- WebSocket base: `ws://localhost:8000/`
- OpenAPI schema JSON: `http://localhost:8000/api/schema/`
- Swagger UI: `http://localhost:8000/api/docs/`

Use `Authorization: Bearer <access_token>` for protected REST endpoints.

## Authentication APIs

### `POST /api/v1/auth/otp/request/`
```json
{
  "phone_number": "+251900000001"
}
```

### `POST /api/v1/auth/otp/verify/`
```json
{
  "phone_number": "+251900000001",
  "code": "123456"
}
```

### `POST /api/v1/auth/token/refresh/`
```json
{
  "refresh": "<refresh_token>"
}
```

### `GET /api/v1/auth/profile/`
Request body: none

### `PATCH /api/v1/auth/profile/`
```json
{
  "full_name": "Nebil F.",
  "emergency_contact": "+251911111111",
  "blood_type": "O+",
  "location": "Addis Ababa"
}
```

### `POST /api/v1/auth/password-reset/request/`
```json
{
  "phone_number": "+251900000001"
}
```

### `POST /api/v1/auth/password-reset/confirm/`
```json
{
  "phone_number": "+251900000001",
  "code": "123456",
  "new_password": "StrongPassword123"
}
```

## Emergency APIs

### `GET /api/v1/emergencies/`
Request body: none

### `POST /api/v1/emergencies/`
```json
{
  "emergency_type": "stroke",
  "patient_description": "Patient is unconscious with severe bleeding",
  "lat": 8.992,
  "lng": 38.752
}
```

### `GET /api/v1/emergencies/{emergency_id}/`
Request body: none

### `POST /api/v1/emergencies/{emergency_id}/select-hospital/`
```json
{
  "hospital_id": "00000000-0000-0000-0000-000000000000"
}
```

### `POST /api/v1/emergencies/{emergency_id}/cancel/`
```json
{}
```

### `PATCH /api/v1/emergencies/{emergency_id}/notes/`
```json
{
  "notes": "Patient stabilized in transit."
}
```

## Hospital APIs

### `GET /api/v1/hospitals/`
Request body: none

### `POST /api/v1/hospitals/`
```json
{
  "name": "St. Raphael",
  "phone": "+251111111111",
  "location": {
    "type": "Point",
    "coordinates": [38.7636, 9.0054]
  },
  "available_beds": 20,
  "available_icu_beds": 8,
  "oxygen_level": "high",
  "has_cardiology": true,
  "has_trauma": true,
  "is_available": true
}
```

### `GET /api/v1/hospitals/nearby/?lat=8.99&lng=38.75&radius=20`
Request body: none

### `GET /api/v1/hospitals/{hospital_id}/`
Request body: none

### `PUT/PATCH /api/v1/hospitals/{hospital_id}/`
```json
{
  "name": "St. Raphael Updated",
  "phone": "+251122233344"
}
```

### `DELETE /api/v1/hospitals/{hospital_id}/`
Request body: none

### `PUT /api/v1/hospitals/resources/`
```json
{
  "available_beds": 15,
  "available_icu_beds": 4,
  "oxygen_level": "medium",
  "has_cardiology": true,
  "has_trauma": true,
  "is_available": true
}
```

### `GET /api/v1/hospitals/incoming/`
Request body: none

### `POST /api/v1/hospitals/approve/{emergency_id}/`
```json
{}
```

### `POST /api/v1/hospitals/reject/{emergency_id}/`
```json
{}
```

### `POST /api/v1/hospitals/arrived/{emergency_id}/`
```json
{}
```

## Ambulance APIs

### `GET /api/v1/ambulances/`
Request body: none

### `POST /api/v1/ambulances/`
```json
{
  "plate_number": "AA-12345",
  "driver": "00000000-0000-0000-0000-000000000000",
  "hospital": "00000000-0000-0000-0000-000000000000",
  "status": "available",
  "current_location": {
    "type": "Point",
    "coordinates": [38.75, 8.99]
  }
}
```

### `POST /api/v1/ambulances/driver/accept/{emergency_id}/`
```json
{}
```

### `PUT/PATCH /api/v1/ambulances/{ambulance_id}/status/`
```json
{
  "status": "en_route",
  "current_location": {
    "type": "Point",
    "coordinates": [38.758, 8.996]
  }
}
```

## Tracking APIs

### `POST /api/v1/tracking/accept-emergency/{ambulance_id}/{emergency_id}/`
```json
{}
```

### `POST /api/v1/tracking/track/{emergency_id}/`
```json
{
  "lat": 8.996,
  "lng": 38.757
}
```

### `POST /api/v1/tracking/pickup-patient/{emergency_id}/`
```json
{}
```

### `POST /api/v1/tracking/complete-mission/{emergency_id}/`
```json
{}
```

## AI APIs

### `GET /api/v1/ai/messages/`
Request body: none

### `POST /api/v1/ai/messages/`
```json
{
  "emergency": "00000000-0000-0000-0000-000000000000",
  "role": "user",
  "content": "Need triage advice"
}
```

### `POST /api/v1/ai/analyze/`
```json
{
  "emergency": "00000000-0000-0000-0000-000000000000",
  "prompt": "Assess urgency and suggest preparation steps"
}
```

## WebSocket URLs (Real-time)

### Emergency tracking room (patient, driver, hospital dashboards)
- URL: `ws://localhost:8000/ws/tracking/{emergency_id}/`
- Access control:
  - Allowed: authenticated emergency `patient` and assigned `driver`
  - Denied: anonymous users and non-participant roles
- Example outgoing payload from driver:
```json
{
  "lat": 8.996,
  "lon": 38.757,
  "heading": 120
}
```
- Broadcast payload:
```json
{
  "lat": 8.996,
  "lon": 38.757,
  "heading": 120
}
```

### Driver dispatch alerts
- URL: `ws://localhost:8000/ws/dispatch/{ambulance_id}/`
- Access control:
  - Allowed: authenticated `driver` linked to `{ambulance_id}`
  - Denied: all other users
- Incoming payload example:
```json
{
  "emergency_id": "00000000-0000-0000-0000-000000000000",
  "patient_lat": 8.99,
  "patient_lon": 38.75,
  "emergency_data": {}
}
```

### Hospital alert channel
- URL: `ws://localhost:8000/ws/hospital/alerts/{hospital_id}/`
- Access control:
  - Allowed: authenticated `hospital_admin` for their own `{hospital_id}`
  - Denied: all other users
- Incoming payload example:
```json
{
  "type": "NEW_EMERGENCY",
  "emergency_id": "00000000-0000-0000-0000-000000000000",
  "patient_name": "Patient Name",
  "eta": "Calculating..."
}
```

# Account Profile Service

This directory is a standalone Django service for the account profile module only.

## Included

- `accounts/`
- `common/`
- `config/`
- `manage.py`

## Active API

- `GET /api/v1/auth/profile/`
- `PATCH /api/v1/auth/profile/`

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py runserver
```

## Notes

- This service is intentionally isolated from the old root project config.
- It uses SQLite by default for local development.
- Authentication integration can be added later without coupling to the old apps.

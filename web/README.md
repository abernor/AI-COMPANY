# Mini POS System Web Dashboard

This is the Level 8 local production-ready Mini POS business system.

## Run
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Create `.env` from `.env.example` and update values if needed.
3. Start the dashboard in production:
   ```bash
   docker compose up --build -d
   ```
4. Open browser at `http://127.0.0.1:5000`

## Docker
Build and run the container:
```bash
cd projects/mini_pos_system/web
docker compose up --build -d
```

The Docker Compose setup now includes:
- automatic restart policy (`unless-stopped`)
- persistent named volumes for database and backups
- a separate backup service for scheduled backup execution
- environment configuration from `.env`
- health checks on `/health`

## Environment
Copy `.env.example` to `.env` and set:
- `SECRET_KEY`
- `POS_DATA_DIR`
- `BACKUP_INTERVAL_MINUTES`
- `BACKUP_RETENTION_DAYS`

## Startup script
Use `start_production.bat` on Windows to build and launch the local server.

## Default users
- admin / admin123
- staff / staff123

## Features
- Web dashboard
- Login system with admin/staff roles
- Product management
- Sales recording
- Sales analytics
- Inventory analytics
- Low stock alerts
- Daily closing report
- PDF export for daily close
- Backup export system
- Automatic scheduled backups
- Local Docker production workflow

# Deployment Guide

## Local Production Deployment

1. Copy `.env.example` to `.env` and update values for your local server.
2. From the web project folder:
   ```bash
   cd projects/mini_pos_system/web
   docker compose up --build -d
   ```
3. Open the dashboard at `http://127.0.0.1:5000`
4. Use `docker compose ps` to verify both services are running.

## Windows Startup
Run `start_production.bat` from the `projects/mini_pos_system/web` folder to build and start the local production services.

## Docker Compose Features
- Persistent database volume: `pos_data`
- Persistent backups volume: `pos_backup`
- Automatic restart policy: `unless-stopped`
- Health check endpoint on `/health`
- Dedicated backup service for scheduled backups
- Environment variables loaded from `.env`

## Environment
Copy `.env.example` to `.env` and set these values:
- `SECRET_KEY`
- `POS_DATA_DIR`
- `BACKUP_INTERVAL_MINUTES`
- `BACKUP_RETENTION_DAYS`

## Notes
- Default credentials: `admin/admin123`, `staff/staff123`
- This is a free, local-only production setup.
- The backup service runs automatically and retains backups for the configured retention period.

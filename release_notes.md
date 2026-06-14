# Mini POS System Release Notes

## Version v1.0

### Release Date
2026-06-15

### Summary
Mini POS System provides a simple console-based point-of-sale solution with product management, transaction handling, total calculation, and daily sales reporting.

### Key Features
- Add and manage products
- Process sales with quantity validation
- Calculate totals and save transactions
- Generate daily sales totals
- SQLite persistence for product and transaction data

### Deployment Notes
- Application uses `data/pos.db` by default
- If the local project data directory cannot be created, the app falls back to a user home directory under `mini_pos_system_data/pos.db`
- Verifies functionality with a full sale and report workflow

### Version Checkpoint
- `v1.0` documented as the first stable release
- A Git repository checkpoint could not be created in this workspace due to local filesystem restrictions preventing `.git` directory creation

## Version v2.0

### Release Date
2026-06-15

### Summary
Upgraded Mini POS Web System to Level 8 local production with Docker Compose, persistent volumes, scheduled database backups, environment configuration, and Windows startup support.

### Key Features
- Local production-ready Docker Compose workflow
- Automatic restart policy and service recovery
- Persistent database and backup volumes
- Scheduled automatic database backups
- Environment configuration via `.env`
- Windows startup script for easy local deployment
- Health endpoint at `/health`

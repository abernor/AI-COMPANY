# Mini POS System Web Release Notes

## Version v2.0

### Release Date
2026-06-15

### Summary
Upgraded Mini POS into a Level 6 production business system with a web dashboard, user roles, analytics, PDF export, and backup support.

### Key Features
- Web dashboard powered by Flask
- Login system with admin and staff roles
- Product management and inventory analytics
- Sales analytics and daily closing report
- Low stock alert system
- Export daily closing report as PDF
- Backup export for the database
- Safe fallback storage when project folder cannot create local data

### Notes
- Default admin login: `admin/admin123`
- Default staff login: `staff/staff123`
- Uses `data/pos.db` by default; falls back to `mini_pos_system_data/pos.db` if needed
- Backup file stored under `data/backups`

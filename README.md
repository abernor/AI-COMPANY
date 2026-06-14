# Mini POS System

Mini POS System is a console-based point-of-sale application for managing products, processing sales, and generating daily sales reports.

## Features
- Product management
- Add sale transactions
- Calculate totals
- Save transactions to SQLite
- Daily sales report

## Run
```bash
cd projects/mini_pos_system
python app.py
```

## Notes
- The app uses `data/pos.db` by default.
- If it cannot create the local `data` folder, it uses a fallback directory in the user home folder.

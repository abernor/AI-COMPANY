# Mini POS System User Manual

## Overview
Mini POS System is a simple console application for managing products, processing sales, and generating daily sales reports.

## Setup
1. Ensure Python 3.7+ is installed.
2. Navigate to the project folder:
   ```bash
   cd projects/mini_pos_system
   ```
3. Run the application:
   ```bash
   python app.py
   ```

## Features

### Product Management
- Add new products with name, price, and stock quantity
- Update stock levels
- View all products

### Add Sale
- Select a product by ID
- Enter quantity
- Confirm the sale
- Sale total is calculated and saved

### Daily Sales Report
- Displays total sales for the current day
- Lists all transactions and totals

## Database
- SQLite database is stored in `data/pos.db` by default
- If the project folder `data` cannot be created, the app uses a fallback directory in the user home folder

## Running a Sale
1. Select `2. Add sale`
2. Enter the product ID
3. Enter quantity
4. Confirm the sale with `y`
5. Use the daily sales report to view totals

## Notes
- Input values are validated
- Sale transactions reduce product stock
- Use `4. Exit` to close the application safely

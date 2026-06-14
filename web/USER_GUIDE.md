# Mini POS System Web User Guide

## Overview
This guide explains how to use the Level 6 Mini POS web dashboard for daily operations.

## Login
1. Open `http://127.0.0.1:5000`
2. Enter default credentials:
   - Admin: `admin` / `admin123`
   - Staff: `staff` / `staff123`
3. Admin users can manage products and run backups.
4. Staff users can record sales and view reports.

## Dashboard
- The dashboard shows sales for today, inventory overview, and low stock alerts.
- Low stock items are highlighted for quick restocking.

## Products
- Admin users can add new products with SKU, price, stock, and low-stock threshold.
- Admin users can also update stock and threshold values for existing products.

## Sales
- Navigate to Sales.
- Enter quantities for products to sell.
- Submit the sale to record the transaction.
- The app checks stock availability before saving.

## Reports
- The Reports page shows sales analytics and inventory totals.
- The Daily Closing page shows todays transaction list and low stock alerts.
- Export the daily close report to PDF for business records.

## Backup
- Admin users can download a backup of the SQLite database from the Backup link.
- Backups are stored under `data/backups` inside the container or project folder.

## Deployment
- Use `python app.py` for local development.
- Use `docker-compose up --build` for container deployment.

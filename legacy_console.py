"""Legacy Mini POS Console System

This file preserves the original console-based Mini POS application
before the Level 6 web upgrade.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
try:
    DATA_DIR.mkdir(exist_ok=True, parents=True)
except OSError:
    fallback_dir = Path.home() / "mini_pos_system_data"
    fallback_dir.mkdir(exist_ok=True, parents=True)
    print(f"Warning: could not create {DATA_DIR}, using fallback database directory {fallback_dir}")
    DATA_DIR = fallback_dir

DB_FILE = DATA_DIR / "pos.db"


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price REAL NOT NULL CHECK(price >= 0.0),
                stock INTEGER NOT NULL CHECK(stock >= 0),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                total REAL NOT NULL CHECK(total >= 0.0),
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transaction_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                unit_price REAL NOT NULL CHECK(unit_price >= 0.0),
                subtotal REAL NOT NULL CHECK(subtotal >= 0.0),
                FOREIGN KEY(transaction_id) REFERENCES transactions(id),
                FOREIGN KEY(product_id) REFERENCES products(id)
            );
            """
        )
        conn.commit()


def prompt_int(prompt_text, minimum=0):
    while True:
        try:
            value = int(input(prompt_text).strip())
            if value < minimum:
                raise ValueError
            return value
        except ValueError:
            print(f"Please enter an integer >= {minimum}.")


def prompt_float(prompt_text, minimum=0.0):
    while True:
        try:
            value = float(input(prompt_text).strip())
            if value < minimum:
                raise ValueError
            return value
        except ValueError:
            print(f"Please enter a number >= {minimum}.")


def prompt_text(prompt_text):
    while True:
        value = input(prompt_text).strip()
        if value:
            return value
        print("Input cannot be empty.")


def add_product():
    print("\n--- Add Product ---")
    name = prompt_text("Product name: ")
    price = prompt_float("Price: ")
    stock = prompt_int("Stock quantity: ")
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO products (name, price, stock, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (name, price, stock, now, now),
        )
        conn.commit()
    print("Product added successfully.")


def update_stock():
    print("\n--- Update Stock ---")
    products = get_products()
    if not products:
        print("No products available.")
        return
    print_products(products)
    product_id = prompt_int("Product ID: ", minimum=1)
    new_stock = prompt_int("New stock quantity: ")
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        cursor = conn.execute("SELECT id FROM products WHERE id = ?", (product_id,))
        if not cursor.fetchone():
            print("Product not found.")
            return
        conn.execute(
            "UPDATE products SET stock = ?, updated_at = ? WHERE id = ?",
            (new_stock, now, product_id),
        )
        conn.commit()
    print("Stock updated successfully.")


def get_products():
    with get_connection() as conn:
        cursor = conn.execute("SELECT id, name, price, stock FROM products ORDER BY name")
        return cursor.fetchall()


def print_products(products):
    print("\nID  Name                 Price   Stock")
    print("-" * 40)
    for prod in products:
        print(f"{prod['id']:<3} {prod['name']:<20} {prod['price']:<7.2f} {prod['stock']}")


def view_products():
    products = get_products()
    if not products:
        print("No products found.")
        return
    print_products(products)


def add_sale():
    print("\n--- Add Sale ---")
    sale_items = []
    while True:
        products = get_products()
        if not products:
            print("No products available.")
            return
        print_products(products)
        product_id = prompt_int("Product ID (0 to finish): ", minimum=0)
        if product_id == 0:
            break
        quantity = prompt_int("Quantity: ", minimum=1)
        with get_connection() as conn:
            cursor = conn.execute("SELECT id, name, price, stock FROM products WHERE id = ?", (product_id,))
            product = cursor.fetchone()
            if not product:
                print("Product not found.")
                continue
            if quantity > product["stock"]:
                print("Insufficient stock.")
                continue
            subtotal = product["price"] * quantity
            sale_items.append({
                "product_id": product_id,
                "name": product["name"],
                "quantity": quantity,
                "unit_price": product["price"],
                "subtotal": subtotal,
            })
            print(f"Added {quantity} x {product['name']} = {subtotal:.2f}")
    if not sale_items:
        print("No items added to the sale.")
        return
    total = sum(item["subtotal"] for item in sale_items)
    print(f"Total: {total:.2f}")
    confirm = input("Confirm sale? (y/n): ").strip().lower()
    if confirm != "y":
        print("Sale cancelled.")
        return
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        cursor = conn.execute("INSERT INTO transactions (total, created_at) VALUES (?, ?)", (total, now))
        transaction_id = cursor.lastrowid
        for item in sale_items:
            conn.execute(
                "INSERT INTO transaction_items (transaction_id, product_id, quantity, unit_price, subtotal) VALUES (?, ?, ?, ?, ?)",
                (transaction_id, item["product_id"], item["quantity"], item["unit_price"], item["subtotal"]),
            )
            conn.execute(
                "UPDATE products SET stock = stock - ?, updated_at = ? WHERE id = ?",
                (item["quantity"], now, item["product_id"]),
            )
        conn.commit()
    print("Sale saved successfully.")


def sales_report():
    print("\n--- Daily Sales Report ---")
    today = datetime.now(timezone.utc).date().isoformat()
    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT id, total, created_at FROM transactions ORDER BY created_at DESC"
        )
        transactions = cursor.fetchall()
    if not transactions:
        print("No sales found.")
        return
    total_sales = 0.0
    for tx in transactions:
        tx_date = tx["created_at"][:10]
        if tx_date == today:
            total_sales += tx["total"]
    print(f"Total sales today ({today}): {total_sales:.2f}")
    print("Transactions:")
    for tx in transactions:
        print(f"#{tx['id']} {tx['created_at']} total {tx['total']:.2f}")


def product_management_menu():
    while True:
        print("\n--- Product Management ---")
        print("1. Add product")
        print("2. Update stock")
        print("3. View products")
        print("4. Back")
        choice = input("Select an option: ").strip()
        if choice == "1":
            add_product()
        elif choice == "2":
            update_stock()
        elif choice == "3":
            view_products()
        elif choice == "4":
            break
        else:
            print("Invalid choice.")


def main_menu():
    initialize_database()
    while True:
        print("\n=== Mini POS Dashboard ===")
        print("1. Manage products")
        print("2. Add sale")
        print("3. Daily sales report")
        print("4. Exit")
        choice = input("Select an option: ").strip()
        if choice == "1":
            product_management_menu()
        elif choice == "2":
            add_sale()
        elif choice == "3":
            sales_report()
        elif choice == "4":
            print("Goodbye!")
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main_menu()

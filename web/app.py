import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
import sqlite3
from flask import Flask, redirect, render_template, request, session, url_for, send_file, flash
from fpdf import FPDF

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("POS_DATA_DIR", BASE_DIR / "data"))
try:
    DATA_DIR.mkdir(exist_ok=True, parents=True)
except OSError:
    DATA_DIR = Path(os.environ.get("POS_DATA_DIR", Path.home() / "mini_pos_system_data"))
    DATA_DIR.mkdir(exist_ok=True, parents=True)
DB_FILE = DATA_DIR / "pos.db"

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change_me_in_production")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

ROLES = ["admin", "staff"]

DEFAULT_USERS = [
    ("admin", "admin123", "admin"),
    ("staff", "staff123", "staff"),
]


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_column(conn, table, column, definition, default=None):
    cursor = conn.execute(f"PRAGMA table_info({table})")
    columns = [row[1] for row in cursor.fetchall()]
    if column not in columns:
        sql = f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        conn.execute(sql)
        if default is not None:
            conn.execute(f"UPDATE {table} SET {column} = ?", (default,))


def initialize_database():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'staff')),
                created_at TEXT NOT NULL
            );
            """
        )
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
        cursor = conn.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            now = datetime.now(timezone.utc).isoformat()
            conn.executemany(
                "INSERT INTO users (username, password, role, created_at) VALUES (?, ?, ?, ?)",
                [(username, password, role, now) for username, password, role in DEFAULT_USERS],
            )
            conn.commit()
        admin_row = conn.execute("SELECT id FROM users WHERE username = ?", ("admin",)).fetchone()
        admin_id = admin_row[0] if admin_row else 1
        ensure_column(conn, "products", "sku", "TEXT NOT NULL DEFAULT ''", "")
        ensure_column(conn, "products", "low_stock_threshold", "INTEGER NOT NULL DEFAULT 5", 5)
        ensure_column(conn, "transactions", "user_id", "INTEGER NOT NULL DEFAULT 1", admin_id)
        conn.commit()


def query_db(query, args=(), one=False):
    with get_connection() as conn:
        cursor = conn.execute(query, args)
        results = cursor.fetchall()
    return results[0] if one and results else results


def current_user():
    if "user_id" not in session:
        return None
    return query_db("SELECT id, username, role FROM users WHERE id = ?", (session["user_id"],), one=True)


def require_login():
    if not current_user():
        return redirect(url_for("login"))


@app.route("/")
def home():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    products = query_db("SELECT * FROM products ORDER BY name")
    low_stock = query_db(
        "SELECT * FROM products WHERE stock <= low_stock_threshold ORDER BY stock ASC"
    )
    today = datetime.now(timezone.utc).date().isoformat()
    sales_today = query_db(
        "SELECT SUM(total) AS total FROM transactions WHERE DATE(created_at) = ?", (today,), one=True
    )
    return render_template(
        "dashboard.html",
        user=user,
        products=products,
        low_stock=low_stock,
        sales_today=sales_today["total"] if sales_today["total"] else 0.0,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        user = query_db(
            "SELECT id, username, role FROM users WHERE username = ? AND password = ?",
            (username, password),
            one=True,
        )
        if user:
            session["user_id"] = user["id"]
            return redirect(url_for("home"))
        flash("Invalid username or password", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/products", methods=["GET", "POST"])
def products():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    if request.method == "POST":
        if user["role"] != "admin":
            flash("Only admin users can add products.", "error")
            return redirect(url_for("products"))
        name = request.form.get("name", "").strip()
        sku = request.form.get("sku", "").strip()
        price = float(request.form.get("price", 0))
        stock = int(request.form.get("stock", 0))
        low_stock_threshold = int(request.form.get("low_stock_threshold", 5))
        now = datetime.now(timezone.utc).isoformat()
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO products (name, sku, price, stock, low_stock_threshold, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (name, sku, price, stock, low_stock_threshold, now, now),
            )
            conn.commit()
        return redirect(url_for("products"))
    products = query_db("SELECT * FROM products ORDER BY name")
    return render_template("products.html", user=user, products=products)


@app.route("/product/<int:product_id>/update", methods=["POST"])
def update_product(product_id):
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    if user["role"] != "admin":
        flash("Only admin users can update product inventory.", "error")
        return redirect(url_for("products"))
    stock = int(request.form.get("stock", 0))
    low_stock_threshold = int(request.form.get("low_stock_threshold", 5))
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        conn.execute(
            "UPDATE products SET stock = ?, low_stock_threshold = ?, updated_at = ? WHERE id = ?",
            (stock, low_stock_threshold, now, product_id),
        )
        conn.commit()
    return redirect(url_for("products"))


@app.route("/sales", methods=["GET", "POST"])
def sales():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    products = query_db("SELECT * FROM products WHERE stock > 0 ORDER BY name")
    if request.method == "POST":
        selected_items = []
        total = 0.0
        for product in products:
            quantity = int(request.form.get(f"quantity_{product['id']}", 0))
            if quantity > 0:
                if quantity > product["stock"]:
                    flash(f"Insufficient stock for {product['name']}", "error")
                    return redirect(url_for("sales"))
                subtotal = quantity * product["price"]
                total += subtotal
                selected_items.append((product["id"], quantity, product["price"], subtotal))
        if not selected_items:
            flash("Add at least one item to complete the sale.", "error")
            return redirect(url_for("sales"))
        now = datetime.now(timezone.utc).isoformat()
        with get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO transactions (user_id, total, created_at) VALUES (?, ?, ?)",
                (user["id"], total, now),
            )
            transaction_id = cursor.lastrowid
            for product_id, quantity, unit_price, subtotal in selected_items:
                conn.execute(
                    "INSERT INTO transaction_items (transaction_id, product_id, quantity, unit_price, subtotal) VALUES (?, ?, ?, ?, ?)",
                    (transaction_id, product_id, quantity, unit_price, subtotal),
                )
                conn.execute(
                    "UPDATE products SET stock = stock - ?, updated_at = ? WHERE id = ?",
                    (quantity, now, product_id),
                )
            conn.commit()
        flash("Sale recorded successfully.", "success")
        return redirect(url_for("sales"))
    return render_template("sales.html", user=user, products=products)


@app.route("/reports")
def reports():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    today = datetime.now(timezone.utc).date().isoformat()
    sales = query_db(
        "SELECT t.id, t.total, t.created_at, u.username FROM transactions t JOIN users u ON t.user_id = u.id ORDER BY t.created_at DESC"
    )
    total_today = query_db(
        "SELECT SUM(total) AS total FROM transactions WHERE DATE(created_at) = ?", (today,), one=True)
    low_stock = query_db(
        "SELECT * FROM products WHERE stock <= low_stock_threshold ORDER BY stock ASC"
    )
    inventory_analytics = query_db(
        "SELECT COUNT(*) AS products_count, SUM(stock) AS total_stock, SUM(price * stock) AS inventory_value FROM products"
    )
    sales_analytics = query_db(
        "SELECT COUNT(*) AS total_sales, SUM(total) AS revenue, AVG(total) AS avg_sale FROM transactions"
    )
    return render_template(
        "reports.html",
        user=user,
        sales=sales,
        total_today=total_today["total"] if total_today["total"] else 0.0,
        low_stock=low_stock,
        inventory_analytics=inventory_analytics[0],
        sales_analytics=sales_analytics[0],
    )


@app.route("/reports/daily-closing")
def daily_closing():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    today = datetime.now(timezone.utc).date().isoformat()
    sales = query_db(
        "SELECT t.id, t.total, t.created_at, u.username FROM transactions t JOIN users u ON t.user_id = u.id WHERE DATE(t.created_at) = ? ORDER BY t.created_at DESC",
        (today,),
    )
    total_today = sum([sale["total"] for sale in sales])
    low_stock = query_db(
        "SELECT * FROM products WHERE stock <= low_stock_threshold ORDER BY stock ASC"
    )
    return render_template(
        "daily_closing.html",
        user=user,
        sales=sales,
        total_today=total_today,
        low_stock=low_stock,
        today=today,
    )


@app.route("/export/pdf")
def export_pdf():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    today = datetime.now(timezone.utc).date().isoformat()
    sales = query_db(
        "SELECT t.id, t.total, t.created_at, u.username FROM transactions t JOIN users u ON t.user_id = u.id WHERE DATE(t.created_at) = ? ORDER BY t.created_at DESC",
        (today,),
    )
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, f"Daily Closing Report - {today}", ln=True)
    pdf.set_font("Arial", "", 12)
    pdf.cell(0, 10, f"Generated by: {user['username']}", ln=True)
    pdf.ln(5)
    pdf.cell(0, 10, f"Total sales: {sum([sale['total'] for sale in sales]):.2f}", ln=True)
    pdf.ln(5)
    pdf.cell(0, 10, "Transactions:", ln=True)
    for sale in sales:
        pdf.cell(0, 8, f"#{sale['id']} | {sale['created_at']} | {sale['username']} | {sale['total']:.2f}", ln=True)
    pdf_path = DATA_DIR / f"daily_closing_{today}.pdf"
    pdf.output(str(pdf_path))
    return send_file(str(pdf_path), as_attachment=True)


@app.route("/backup")
def backup():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    if user["role"] != "admin":
        flash("Only admin users can create backups.", "error")
        return redirect(url_for("home"))
    backup_dir = DATA_DIR / "backups"
    backup_dir.mkdir(exist_ok=True, parents=True)
    backup_file = backup_dir / f"pos_backup_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.db"
    with get_connection() as conn:
        with sqlite3.connect(str(backup_file)) as backup_conn:
            conn.backup(backup_conn)
    return send_file(str(backup_file), as_attachment=True)


def gather_company_status():
    """Collect real operational metrics for the company command center.

    Every value here is derived from the live POS database or the filesystem —
    there is no simulated or hard-coded activity.
    """
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()

    # --- System health ---------------------------------------------------
    system = {"database": False, "tables_ok": False, "data_dir_writable": False}
    required_tables = {"users", "products", "transactions", "transaction_items"}
    try:
        with get_connection() as conn:
            names = {row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()}
        system["database"] = True
        system["tables_ok"] = required_tables.issubset(names)
    except sqlite3.Error:
        pass
    system["data_dir_writable"] = os.access(DATA_DIR, os.W_OK)
    system["healthy"] = all(
        (system["database"], system["tables_ok"], system["data_dir_writable"])
    )

    # --- Business KPIs ---------------------------------------------------
    totals = query_db(
        "SELECT COUNT(*) AS sales_count, COALESCE(SUM(total), 0) AS revenue, "
        "COALESCE(AVG(total), 0) AS avg_sale FROM transactions",
        one=True,
    )
    today_row = query_db(
        "SELECT COUNT(*) AS count, COALESCE(SUM(total), 0) AS total "
        "FROM transactions WHERE DATE(created_at) = ?",
        (today,),
        one=True,
    )
    inventory = query_db(
        "SELECT COUNT(*) AS product_count, COALESCE(SUM(stock), 0) AS total_stock, "
        "COALESCE(SUM(price * stock), 0) AS inventory_value FROM products",
        one=True,
    )
    low_stock = query_db(
        "SELECT * FROM products WHERE stock <= low_stock_threshold ORDER BY stock ASC"
    )
    business = {
        "revenue_total": round(totals["revenue"], 2),
        "sales_count": totals["sales_count"],
        "avg_sale": round(totals["avg_sale"], 2),
        "revenue_today": round(today_row["total"], 2),
        "sales_today": today_row["count"],
        "product_count": inventory["product_count"],
        "total_stock": inventory["total_stock"],
        "inventory_value": round(inventory["inventory_value"], 2),
        "low_stock_count": len(low_stock),
    }

    # --- 7-day sales trend ----------------------------------------------
    sales_trend = []
    for offset in range(6, -1, -1):
        day = (now.date() - timedelta(days=offset)).isoformat()
        row = query_db(
            "SELECT COUNT(*) AS count, COALESCE(SUM(total), 0) AS total "
            "FROM transactions WHERE DATE(created_at) = ?",
            (day,),
            one=True,
        )
        sales_trend.append(
            {"date": day, "total": round(row["total"], 2), "count": row["count"]}
        )

    # --- Departments (state derived from real metrics) ------------------
    backups_dir = DATA_DIR / "backups"
    last_backup = None
    if backups_dir.exists():
        backup_files = sorted(backups_dir.glob("pos_backup_*.db"))
        if backup_files:
            last_backup = datetime.fromtimestamp(
                backup_files[-1].stat().st_mtime, tz=timezone.utc
            ).isoformat()
    departments = [
        {
            "name": "Sales",
            "metric": f"{today_row['count']} sale(s) today",
            "state": "active" if today_row["count"] > 0 else "idle",
        },
        {
            "name": "Inventory",
            "metric": f"{inventory['product_count']} product(s), {len(low_stock)} low",
            "state": "warning" if low_stock else "healthy",
        },
        {
            "name": "Finance",
            "metric": f"{business['revenue_total']:.2f} total revenue",
            "state": "healthy",
        },
        {
            "name": "Operations",
            "metric": f"last backup {last_backup[:10] if last_backup else 'none'}",
            "state": "healthy" if last_backup else "attention",
        },
        {
            "name": "System",
            "metric": "all services online" if system["healthy"] else "check required",
            "state": "healthy" if system["healthy"] else "critical",
        },
    ]

    # --- Recent activity feed -------------------------------------------
    recent = query_db(
        "SELECT t.id, t.total, t.created_at, u.username FROM transactions t "
        "JOIN users u ON t.user_id = u.id ORDER BY t.created_at DESC LIMIT 10"
    )
    activity = [
        {
            "id": row["id"],
            "total": round(row["total"], 2),
            "created_at": row["created_at"],
            "username": row["username"],
        }
        for row in recent
    ]

    return {
        "generated_at": now.isoformat(),
        "system": system,
        "business": business,
        "sales_trend": sales_trend,
        "departments": departments,
        "activity": activity,
    }


@app.route("/command-center")
def command_center():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    status = gather_company_status()
    return render_template(
        "command_center.html",
        user=user,
        status=status,
        title="AI Company Command Center",
    )


@app.route("/api/company-status")
def api_company_status():
    if not current_user():
        return {"error": "unauthorized"}, 401
    return gather_company_status(), 200


@app.route("/health")
def health():
    return {"status": "healthy"}, 200


initialize_database()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

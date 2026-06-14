# Mini POS System Database Design

## Storage Location
- SQLite database file stored in `projects/mini_pos_system/data/pos.db` by default
- If the local `data` folder cannot be created, the app falls back to a user home directory under `mini_pos_system_data/pos.db`

## Tables

### `products`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `name` TEXT NOT NULL
- `price` REAL NOT NULL CHECK(price >= 0.0)
- `stock` INTEGER NOT NULL CHECK(stock >= 0)
- `created_at` TEXT NOT NULL
- `updated_at` TEXT NOT NULL

### `transactions`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `total` REAL NOT NULL CHECK(total >= 0.0)
- `created_at` TEXT NOT NULL

### `transaction_items`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `transaction_id` INTEGER NOT NULL
- `product_id` INTEGER NOT NULL
- `quantity` INTEGER NOT NULL CHECK(quantity > 0)
- `unit_price` REAL NOT NULL CHECK(unit_price >= 0.0)
- `subtotal` REAL NOT NULL CHECK(subtotal >= 0.0)
- Foreign keys: `transaction_id` -> `transactions(id)`, `product_id` -> `products(id)`

## Design Notes
- Use SQLite for lightweight local persistence
- Separate products and transactions for easy reporting
- Track transaction item details for audit and receipts
- Use `created_at` timestamps for daily sales report

# Mini POS System Cashier Interface Design

## Interface Goals
- Fast cashier workflow
- Minimal prompts
- Clear transaction totals
- Simple product management

## Menu Flow

```
=== Mini POS Dashboard ===
1. Manage products
2. Add sale
3. Daily sales report
4. Exit
```

## Product Management Flow
```
--- Product Management ---
1. Add product
2. Update stock
3. View products
4. Back
```

## Add Sale Flow
- Select product by ID
- Enter quantity
- Confirm item added
- Repeat until checkout
- Display total
- Save transaction

## Daily Sales Report
- Show total sales for today
- List transactions and totals

## UX Design Notes
- Use numeric menu selection
- Validate all entries
- Keep line length narrow for console readability
- Show success and error messages clearly

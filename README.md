# Online Vehicle Sales System (OVSS) - Prototype

Mini-project for Software Engineering (CSE 5th semester, Techno Main Salt Lake).
Python Flask + SQLite + HTML/CSS/JavaScript with Bootstrap. Built from the OVSS SRS v1.0.

## Run it
```
python -m venv venv
venv\Scripts\activate        # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000. The database (`ovss.db`) is created and seeded with 12 vehicles on first run.

## Demo accounts
| Role | Login | Password |
| --- | --- | --- |
| Customer | demo@ovss.com | Demo@1234 |
| Dealer/Admin | admin@ovss.com | Admin@123 |

## SRS coverage
| SRS section | Feature | Status |
| --- | --- | --- |
| 3.2.1 | Registration and login (hashed passwords, validation, blocked-account check) | Done |
| 3.2.2 | Vehicle search and filtering (keyword, type, fuel, transmission, price range, sort) | Done |
| 3.2.3 | Vehicle details and availability check | Done |
| 3.2.4 | Vehicle comparison (2 to 3 vehicles, side by side) | Done |
| 3.2.5 | EMI calculator (EMI, total interest, total payable) | Done |
| 3.2.6 | Test drive booking (slot clash and past-date checks, cancel) | Done |
| 3.2.7 | Online vehicle booking (variant, colour, showroom) | Done |
| 3.2.8 | Online payment | Simulated gateway (UPI, card, net banking) |
| 3.2.9 | Order tracking and invoice/receipt | Done |
| 3.2.10 | Inventory management (add, edit, activate/deactivate) | Done |
| 3.2.11 | Notifications | In-app list; email/SMS simulated in the console |

## Sandbox payment rules
Card ending `0000` is declined (insufficient funds); card ending `9999` fails (gateway failure); any other valid details succeed.
Stock is reduced by one when a booking payment succeeds.

## Project layout
```
app.py            routes, validation, database setup and seed data
templates/        Jinja2 pages (customer pages and admin pages)
static/style.css  styling
```

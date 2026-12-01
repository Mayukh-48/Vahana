# Vahana: Online Vehicle Sales System (OVSS)

**Compare. Calculate. Drive.**

Vahana is a web-based vehicle sales platform where customers search and compare vehicles, calculate EMIs, book test drives, reserve a vehicle with an online booking payment and track their orders, while dealers manage inventory, orders and test drives from an admin panel.

**Live demo:** https://vahana-9wwu.onrender.com/
*(Hosted on a free Render instance. The first load after a period of inactivity can take up to a minute.)*

---

## Highlights

The three features that set the system apart from a plain catalogue:

| Feature | What it does |
| --- | --- |
| **Side-by-side comparison** | Compare 2 to 3 vehicles on price, fuel, transmission, mileage, engine, power and seating. |
| **EMI calculator** | Computes the monthly instalment, total interest and total payable from price, down payment, interest rate and tenure. It can be opened pre-filled from any vehicle or order. |
| **Test drive booking** | Pick a date and time slot for any in-stock vehicle. Past dates and already-booked slots are rejected, and bookings can be cancelled. |

## Features

| Feature | Status |
| --- | --- |
| Registration and login: validation, hashed passwords, blocked-account check, role-based access | Done |
| Vehicle search and filtering: keyword, type, fuel, transmission, price range, sorting | Done |
| Vehicle details and live stock availability | Done |
| Vehicle comparison (2 to 3 vehicles) | Done |
| EMI calculator | Done |
| Test drive booking and cancellation | Done |
| Online vehicle booking: variant, colour, showroom | Done |
| Online payment (UPI, card, net banking) | Simulated gateway |
| Order tracking and printable invoice/receipt | Done |
| Inventory management: add, edit, activate/deactivate vehicles | Done |
| Notifications | In-app inbox; email/SMS simulated in the server console |

**Admin panel:** dashboard (active vehicles, units in stock, orders, revenue, scheduled test drives, low-stock alerts), vehicle management, order status updates, test drive management.

## Tech stack

| Layer | Technology |
| --- | --- |
| Back end | Python 3, Flask |
| Database | SQLite (created and seeded automatically on first run) |
| Front end | HTML, CSS, JavaScript, Bootstrap 5, Jinja2 templates |
| Hosting | Render (auto-deploys from `main`) with Gunicorn |

## Getting started

**Requirements:** Python 3.10 or newer.

```bash
git clone https://github.com/Mayukh-48/Vahana.git
cd Vahana

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. On first run the app creates `ovss.db` and seeds 12 vehicles and two demo accounts. To reset the data, stop the app and delete `ovss.db`.

### Demo accounts

| Role | Login | Password |
| --- | --- | --- |
| Customer | `demo@ovss.com` | `Demo@1234` |
| Dealer / Admin | `admin@ovss.com` | `Admin@123` |

You can also register a new customer account. Passwords need at least 8 characters with letters and numbers, and mobile numbers must be valid 10-digit Indian numbers.

### Trying the payment flow

The payment gateway is simulated. Any valid details succeed except these test values:

| Input | Result |
| --- | --- |
| Card number ending `0000` | Declined: insufficient funds |
| Card number ending `9999` | Failed: payment gateway failure |
| Any other valid UPI ID, card or bank | Success |

A successful payment confirms the order, generates the invoice and reduces stock by one.

## Business rules

- **Booking amount:** 2% of the vehicle price for the chosen variant, rounded to the nearest ₹100. The balance is payable at delivery.
- **Variants:** Base, Mid and Top. Each level adds ₹40,000 to the base price.
- **Order lifecycle:** Placed, Confirmed, Ready for delivery, Delivered. Orders move past *Placed* only after payment. Unpaid orders can be cancelled; paid orders cannot be cancelled online.
- **Comparison:** 2 to 3 vehicles at a time.
- **EMI limits:** tenure 6 to 84 months, interest rate above 0% and up to 30% a year, down payment lower than the price.
- **Test drives:** one booking per vehicle, date and time slot, and the date must be today or later.
- **Formula:** `EMI = P × r × (1 + r)^n / ((1 + r)^n − 1)`, where P is the loan amount, r the monthly rate and n the number of months.

## Project structure

```
Vahana/
├── app.py              # routes, validation, business logic, database setup and seed data
├── requirements.txt    # Flask, Gunicorn
├── render.yaml         # Render deployment configuration
├── templates/          # Jinja2 pages (customer and admin)
└── static/
    ├── style.css       # bone/lime/ink design tokens, Big Shoulders Display/Figtree/JetBrains Mono, .plate IDs, light & dark themes
    ├── favicon.svg
    └── images/         # local vehicle photos used by the seed data
```

## Deployment

The repository includes a `render.yaml` blueprint. Pushing to `main` triggers an automatic deploy on Render, which runs:

```
pip install -r requirements.txt
gunicorn app:app --workers 1 --threads 4 --bind 0.0.0.0:$PORT
```

Set the `OVSS_SECRET` environment variable for the session key. The blueprint generates one automatically.

## Known limitations

This is a prototype, not a production system.

- Payment and email/SMS are simulated; no real money or messages are sent.
- SQLite on Render's free tier is ephemeral, so data resets on restart or redeploy.
- Forms do not yet include CSRF tokens.
- There is no admin screen for blocking or unblocking users; the login check for blocked accounts is in place.
- Vehicle delivery, RTO registration, insurance and loan sanctioning are out of scope.

**Future work:** loan-partner integration, trade-in valuation, insurance and RTO assistance, 360° vehicle views, a mobile app and AI-based recommendations.

## Author

**Mayukh Saha**
# Vahana - Online Vehicle Sales System

**Compare. Calculate. Drive.**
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
| 3.2.2 | Vehicle search and filtering (homepage hero search, quick links, type, fuel, transmission, price range, sort) | Done |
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

## UI & homepage notes
- **Brand & tagline:** User-facing pages, titles (`- Vahana`), navbar, footer (`Vahana — Compare. Calculate. Drive. Payment and email/SMS are simulated; prices are indicative.`), and welcome notifications use **Vahana** and **Compare. Calculate. Drive.** (with `<meta name="description">` and `static/favicon.svg` in `base.html`), while keeping **Online Vehicle Sales System** as the descriptive system name under the brand on the booking receipt and in the README title (and keeping `ovss.db` and demo logins unchanged). The inline SVG `logo_mark` macro (`templates/macros.html`) appears in the navbar (`Vahana home`), on the receipt header, and above the login and register forms.
- **Homepage hero:** Deep teal panel (`--hero-bg: #0D4D45` in light mode) with white headline, **Vahana · Compare. Calculate. Drive.** tagline, search bar (`?q=`), and quick-browse icon pill links for `Hatchback`, `Sedan`, `SUV` (`?type=...`), and `EV` (`?fuel=Electric`) backed by the existing `/` query logic, followed by a 3-card feature strip (**Compare side by side** scrolling to `#catalogue`, **Instant EMI** opening `/emi`, and **Book a test drive** opening `/testdrive` to pick any in-stock vehicle).
- **Visual design:** Light mode uses a cool-tinted page background (`#EDF3F5`) with white cards (`#FFFFFF`), soft-tinted photo tiles (`--vtile-bg`), amber-accented card price boxes (`--price-bg`), and teal hover borders (`--teal`), paired with `Syne` (via `--font-brand`) for the **Vahana** wordmark, `Sora` headings, `Manrope` body text, and sticky-footer layout (all colours stored as CSS variables in `static/style.css`; dark theme unchanged).
- **Form feedback:** Auth, catalogue filter, EMI, test drive, booking, payment, and admin vehicle forms show short hints under fields, inline validation errors (`.is-invalid` / `.invalid-feedback`) next to invalid fields, and keep typed values on validation failure (excluding passwords and card CVV).
- **Vehicle images:** The `vehicles` table has an `image` column (with an **Image URL** field in the admin vehicle form). All 12 seeded models use local studio photos in `static/images/`, while vehicles without an image (such as a blank admin entry) fall back to the coloured SVG illustration.
- **Vehicle cards:** Each catalogue card displays key specs at a glance (`fuel`, `transmission`, and `mileage` chips) alongside a pill stock badge (`In stock (N)`, `Only N left`, or `Out of stock`), a **View details** link, and the **Compare** checkbox.
- **Booking flow & summary:** The booking flow (`book.html`, `pay.html`, `order.html`) displays a 3-step progress indicator (**Choose options**, **Pay**, **Confirmed**), and the booking form previews the vehicle price, 2% booking amount due now, and balance payable at delivery before submission (updating dynamically when the variant changes). The payment page (`/pay/<oid>`) and order details (`/orders/<oid>`) include a **Calculate EMI for this vehicle** link/button that pre-fills `/emi?vehicle=<vid>&price=<amount>` using the order's variant price. Unpaid orders can be cancelled via **Cancel payment** on the payment page (`/pay/<oid>`), **My orders** (`/orders`), or **Order details** (`/orders/<oid>`).
- **Theme toggle & accessibility:** Navbar includes a **Dark mode / Light mode** toggle that saves the preference in browser `localStorage` (`ovss-theme`) via Bootstrap's `data-bs-theme`, paired with dark-mode contrast tokens, responsive mobile rules (including a 2x2 order tracking grid and stacked booking steps on small screens), and visible `:focus-visible` outlines.
- **Empty states, alerts & buttons:** Empty list/search/error pages include clear next-action buttons (`Browse vehicles`, `Reset all filters`, `Back to dashboard`), flash messages use dismissible Bootstrap alerts, and action buttons use explicit labels (`Search vehicles`, `Clear filters`, `View order`, `Pay booking amount`, `Cancel test drive`, `Update status`, `Edit vehicle`).
- **Sticky action & compare bars:** On the vehicle detail page (`/vehicle/<vid>`), small screens (`< 768px`) show a fixed bottom bar with **Book**, **Test drive**, and **EMI** (or **Out of stock** and **Calculate EMI** when out of stock). On `/`, the compare selection bar sits sticky at the bottom of the vehicle list.

## Project layout
```
app.py            routes, validation, database setup and seed data
templates/        Jinja2 pages (customer pages and admin pages)
static/style.css   styling and visual design tokens
static/favicon.svg  Vahana SVG browser favicon
static/images/      local vehicle photos used by the seed data
```

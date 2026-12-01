"""Online Vehicle Sales System (OVSS) - prototype.
Flask + SQLite + Bootstrap. Payment gateway and email/SMS are simulated (see SPMP 3.b)."""
import os, re, random, sqlite3
from datetime import datetime, date
from functools import wraps
from flask import (Flask, g, render_template, request, redirect, url_for,
                   session, flash, abort)
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "ovss.db")
app = Flask(__name__)
app.secret_key = os.environ.get("OVSS_SECRET", "dev-secret-change-me")

SHOWROOMS = ["Salt Lake, Kolkata", "Park Street, Kolkata", "Howrah"]
SLOTS = ["10:00 AM", "11:30 AM", "01:00 PM", "03:00 PM", "04:30 PM"]
STATUSES = ["Placed", "Confirmed", "Ready for delivery", "Delivered"]
TD_STATUSES = ["Scheduled", "Confirmed", "Completed", "Cancelled"]
BANKS = ["State Bank of India", "HDFC Bank", "ICICI Bank", "Axis Bank"]
MAX_COMPARE = 3
VARIANT_STEP = 40000          # price added per variant level
BOOKING_RATE = 0.02           # booking amount = 2% of order amount

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
  mobile TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'customer', active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS vehicles(
  id INTEGER PRIMARY KEY, brand TEXT NOT NULL, model TEXT NOT NULL, type TEXT NOT NULL,
  fuel TEXT NOT NULL, transmission TEXT NOT NULL, price INTEGER NOT NULL,
  mileage TEXT, engine TEXT, power TEXT, seats INTEGER, color TEXT DEFAULT '#888888',
  image TEXT, variants TEXT, colours TEXT, stock INTEGER NOT NULL DEFAULT 0, description TEXT,
  active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS test_drives(
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, vehicle_id INTEGER NOT NULL,
  date TEXT NOT NULL, slot TEXT NOT NULL, contact TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Scheduled', created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders(
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, vehicle_id INTEGER NOT NULL,
  variant TEXT, colour TEXT, showroom TEXT, cust_name TEXT, cust_mobile TEXT, cust_city TEXT,
  amount INTEGER NOT NULL, booking_amount INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'Placed', payment_status TEXT NOT NULL DEFAULT 'Unpaid',
  created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payments(
  id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, method TEXT, detail TEXT,
  txn_id TEXT, amount INTEGER, status TEXT, reason TEXT, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notifications(
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, message TEXT NOT NULL,
  is_read INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL);
"""

# brand, model, type, fuel, transmission, price, mileage, engine, power, seats, colour, stock, image
SEED = [
 ("Maruti Suzuki", "Swift", "Hatchback", "Petrol", "Manual", 650000, "24 km/l", "1197 cc", "82 bhp", 5, "#C0392B", 6, "/static/images/swift.jpg"),
 ("Hyundai", "i20", "Hatchback", "Petrol", "Manual", 780000, "20 km/l", "1197 cc", "83 bhp", 5, "#2E86C1", 4, "/static/images/i20.jpg"),
 ("Maruti Suzuki", "Dzire", "Sedan", "CNG", "Manual", 900000, "31 km/kg", "1197 cc", "76 bhp", 5, "#B8C2C6", 5, "/static/images/dzire.jpg"),
 ("Honda", "City", "Sedan", "Petrol", "Automatic", 1240000, "17.8 km/l", "1498 cc", "119 bhp", 5, "#5D6D7E", 3, "/static/images/city.jpg"),
 ("Tata", "Nexon", "SUV", "Diesel", "Manual", 1150000, "23 km/l", "1497 cc", "113 bhp", 5, "#16A085", 5, "/static/images/nexon.jpg"),
 ("Tata", "Nexon EV", "SUV", "Electric", "Automatic", 1490000, "465 km range", "40.5 kWh", "143 bhp", 5, "#1F618D", 2, "/static/images/nexon-ev.jpg"),
 ("Hyundai", "Creta", "SUV", "Petrol", "Automatic", 1500000, "17 km/l", "1497 cc", "113 bhp", 5, "#34495E", 4, "/static/images/creta.jpg"),
 ("Kia", "Seltos", "SUV", "Diesel", "Automatic", 1650000, "20 km/l", "1493 cc", "114 bhp", 5, "#A04000", 3, "/static/images/seltos.jpg"),
 ("Skoda", "Slavia", "Sedan", "Petrol", "Automatic", 1700000, "18.7 km/l", "1498 cc", "148 bhp", 5, "#7D3C98", 0, "/static/images/slavia.jpg"),
 ("Mahindra", "XUV700", "SUV", "Diesel", "Automatic", 2000000, "16 km/l", "2184 cc", "182 bhp", 7, "#2C3E50", 2, "/static/images/xuv700.jpg"),
 ("Toyota", "Innova Hycross", "MUV", "Hybrid", "Automatic", 2000000, "23 km/l", "1987 cc", "183 bhp", 7, "#D5D8DC", 3, "/static/images/innova-hycross.jpg"),
 ("MG", "ZS EV", "SUV", "Electric", "Automatic", 1800000, "461 km range", "50.3 kWh", "174 bhp", 5, "#117A65", 1, "/static/images/zs-ev.jpg"),
]


# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db:
        db.close()


def q(sql, args=(), one=False):
    rows = get_db().execute(sql, args).fetchall()
    return (rows[0] if rows else None) if one else rows


def run(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(SCHEMA)
    if not db.execute("SELECT 1 FROM vehicles").fetchone():
        for b, m, t, f, tr, p, mi, en, pw, se, c, st, img in SEED:
            db.execute(
                "INSERT INTO vehicles(brand,model,type,fuel,transmission,price,mileage,engine,power,seats,"
                "color,image,variants,colours,stock,description) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (b, m, t, f, tr, p, mi, en, pw, se, c, img, "Base,Mid,Top",
                 "Pearl White,Midnight Black,Silver Grey", st,
                 f"The {b} {m} is a {tr.lower()} {f.lower()} {t.lower()} with seating for {se}."))
    if not db.execute("SELECT 1 FROM users").fetchone():
        db.execute("INSERT INTO users(name,email,mobile,password_hash,role) VALUES(?,?,?,?,?)",
                   ("Dealer Admin", "admin@ovss.com", "9000000001", generate_password_hash("Admin@123"), "admin"))
        db.execute("INSERT INTO users(name,email,mobile,password_hash,role) VALUES(?,?,?,?,?)",
                   ("Demo Customer", "demo@ovss.com", "9000000002", generate_password_hash("Demo@1234"), "customer"))
    db.commit()
    db.close()


# ---------------------------------------------------------------- helpers
@app.template_filter("inr")
def inr(v):
    s = str(int(round(v or 0)))
    if len(s) <= 3:
        return "₹" + s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return "₹" + ",".join(parts + [tail])


@app.template_filter("oid")
def oid_fmt(i):
    return f"ORD{int(i):05d}"


@app.template_filter("tdid")
def tdid_fmt(i):
    return f"TD{int(i):05d}"


@app.context_processor
def inject():
    unread = 0
    if g.get("user"):
        unread = q("SELECT COUNT(*) c FROM notifications WHERE user_id=? AND is_read=0",
                   (g.user["id"],), one=True)["c"]
    return dict(unread=unread, MAX_COMPARE=MAX_COMPARE)


@app.before_request
def load_user():
    uid = session.get("uid")
    g.user = q("SELECT * FROM users WHERE id=?", (uid,), one=True) if uid else None
    if uid and (g.user is None or not g.user["active"]):
        session.clear()
        g.user = None


def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        if not g.user:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.full_path.rstrip("?")))
        return f(*a, **k)
    return wrapper


def admin_required(f):
    @wraps(f)
    @login_required
    def wrapper(*a, **k):
        if g.user["role"] != "admin":
            abort(403)
        return f(*a, **k)
    return wrapper


def notify(user_id, message):
    run("INSERT INTO notifications(user_id,message,created) VALUES(?,?,?)", (user_id, message, now()))
    print(f"[SIMULATED EMAIL/SMS to user {user_id}] {message}")   # stands in for the email/SMS gateway


def to_num(s, cast=float):
    try:
        return cast(str(s).strip())
    except (TypeError, ValueError):
        return None


def valid_password(pw):
    return len(pw) >= 8 and re.search(r"[A-Za-z]", pw) and re.search(r"\d", pw)


def get_vehicle(vid, active_only=True):
    v = q("SELECT * FROM vehicles WHERE id=?", (vid,), one=True)
    if v is None or (active_only and not v["active"]):
        abort(404)
    return v


def own_order(oid):
    o = q("SELECT o.*, v.brand, v.model, v.color FROM orders o JOIN vehicles v ON v.id=o.vehicle_id "
          "WHERE o.id=?", (oid,), one=True)
    if o is None:
        abort(404)
    if o["user_id"] != g.user["id"] and g.user["role"] != "admin":
        abort(403)
    return o


def variant_options(v):
    names = [x.strip() for x in (v["variants"] or "Base").split(",") if x.strip()]
    return [(n, v["price"] + i * VARIANT_STEP) for i, n in enumerate(names)]


def colour_options(v):
    return [x.strip() for x in (v["colours"] or "White").split(",") if x.strip()]


def calc_emi(p, annual, months):
    r = annual / 12 / 100
    f = (1 + r) ** months
    emi = p * r * f / (f - 1)
    return emi, emi * months - p, emi * months


# ---------------------------------------------------------------- auth (3.2.1)
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = {k: request.form.get(k, "").strip() for k in ("name", "email", "mobile")}
        pw = request.form.get("password", "")
        errors = {}
        if not f["name"]:
            errors["name"] = "Enter your name."
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", f["email"]):
            errors["email"] = "Enter a valid email address."
        if not re.fullmatch(r"[6-9]\d{9}", f["mobile"]):
            errors["mobile"] = "Enter a valid 10-digit mobile number."
        if not valid_password(pw):
            errors["password"] = "Password is weak: use at least 8 characters with letters and numbers."
        if not errors and q("SELECT 1 FROM users WHERE email=? OR mobile=?", (f["email"].lower(), f["mobile"]), one=True):
            errors["email"] = "This email or mobile number is already registered."
        if errors:
            for e in errors.values():
                flash(e, "error")
            return render_template("register.html", f=f, errors=errors), 400
        uid = run("INSERT INTO users(name,email,mobile,password_hash) VALUES(?,?,?,?)",
                  (f["name"], f["email"].lower(), f["mobile"], generate_password_hash(pw)))
        notify(uid, "Welcome to Vahana. Your account is ready.")
        flash("Registration complete. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", f={}, errors={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        raw_ident = request.form.get("email", "").strip()
        ident = raw_ident.lower()
        u = q("SELECT * FROM users WHERE email=? OR mobile=?", (ident, ident), one=True)
        if u and not u["active"]:
            flash("This account is blocked. Contact the dealership.", "error")
        elif u and check_password_hash(u["password_hash"], request.form.get("password", "")):
            session.clear()
            session["uid"] = u["id"]
            nxt = request.args.get("next", "")
            if not (nxt.startswith("/") and not nxt.startswith("//")):
                nxt = url_for("admin_dashboard") if u["role"] == "admin" else url_for("index")
            return redirect(nxt)
        else:
            flash("Invalid email/mobile or password.", "error")
        return render_template("login.html", f={"email": raw_ident}), 401
    return render_template("login.html", f={})


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


# ---------------------------------------------------------------- catalogue (3.2.2 - 3.2.4)
@app.route("/")
def index():
    qs = request.args.get("q", "").strip()
    sql, args = "SELECT * FROM vehicles WHERE active=1", []
    if qs:
        sql += " AND (brand LIKE ? OR model LIKE ? OR brand || ' ' || model LIKE ?)"
        args += [f"%{qs}%"] * 3
    for col in ("type", "fuel", "transmission"):
        val = request.args.get(col, "")
        if val:
            sql += f" AND {col}=?"
            args.append(val)
    lo, hi = to_num(request.args.get("min_price")), to_num(request.args.get("max_price"))
    errors = {}
    if request.args.get("min_price") and lo is None:
        errors["min_price"] = "Enter prices as numbers."
    if request.args.get("max_price") and hi is None:
        errors["max_price"] = "Enter prices as numbers."
    if errors:
        flash("Enter prices as numbers.", "error")
        lo = hi = None
    elif lo is not None and hi is not None and lo > hi:
        msg = "Invalid price range: the minimum is higher than the maximum."
        errors["min_price"] = msg
        errors["max_price"] = msg
        flash(msg, "error")
        lo = hi = None
    if lo is not None:
        sql += " AND price>=?"
        args.append(lo)
    if hi is not None:
        sql += " AND price<=?"
        args.append(hi)
    order = {"price_asc": "price ASC", "price_desc": "price DESC"}.get(request.args.get("sort"), "brand, model")
    vehicles = q(sql + " ORDER BY " + order, args)
    featured_list = q("SELECT * FROM vehicles WHERE active=1 AND stock>0 AND image!='' ORDER BY id LIMIT 5")
    featured = featured_list[0] if featured_list else None
    opts = {c: [r[0] for r in q(f"SELECT DISTINCT {c} FROM vehicles WHERE active=1 ORDER BY 1")]
            for c in ("type", "fuel", "transmission")}
    return render_template("index.html", vehicles=vehicles, featured=featured, featured_list=featured_list, opts=opts, a=request.args, errors=errors)


@app.route("/vehicle/<int:vid>")
def vehicle(vid):
    return render_template("vehicle.html", v=get_vehicle(vid))


@app.route("/compare")
def compare():
    ids = list(dict.fromkeys(request.args.getlist("ids", type=int)))
    if len(ids) < 2:
        flash("Select at least two vehicles to compare.", "error")
        return redirect(url_for("index"))
    if len(ids) > MAX_COMPARE:
        flash(f"You can compare up to {MAX_COMPARE} vehicles at a time.", "error")
        return redirect(url_for("index"))
    vs = [q("SELECT * FROM vehicles WHERE id=? AND active=1", (i,), one=True) for i in ids]
    if any(v is None for v in vs):
        flash("One of the selected vehicles is no longer available.", "error")
        return redirect(url_for("index"))
    return render_template("compare.html", vs=vs)


# ---------------------------------------------------------------- EMI (3.2.5)
@app.route("/emi")
def emi():
    vehicles = q("SELECT id, brand, model, price FROM vehicles WHERE active=1 ORDER BY brand, model")
    a, result, errors = request.args, None, {}
    v = q("SELECT * FROM vehicles WHERE id=? AND active=1", (a.get("vehicle", type=int),), one=True) \
        if a.get("vehicle") else None
    raw_price = a.get("price")
    # Prefer the URL/form price when given (e.g. an order's variant price); otherwise fall back to the vehicle's base price.
    if raw_price is not None and raw_price.strip():
        price_val = raw_price.strip()
    elif v and "price" not in a:
        price_val = v["price"]
    else:
        price_val = ""
    if "calc" in a:
        price = to_num(raw_price) if (raw_price is not None and raw_price.strip()) else (v["price"] if v else None)
        down, rate, months = to_num(a.get("down") or 0), to_num(a.get("rate")), to_num(a.get("tenure"), int)
        if price is None or price <= 0:
            errors["price"] = "Choose a vehicle or enter a valid price."
        if down is None or down < 0:
            errors["down"] = "Enter a valid down payment."
        elif price and down >= price:
            errors["down"] = "Down payment must be less than the vehicle price."
        if rate is None or rate <= 0 or rate > 30:
            errors["rate"] = "Interest rate must be greater than 0 and at most 30% a year."
        if months is None or not 6 <= months <= 84:
            errors["tenure"] = "Tenure must be between 6 and 84 months."
        if errors:
            for e in errors.values():
                flash(e, "error")
        else:
            loan = price - down
            e, interest, total = calc_emi(loan, rate, months)
            result = dict(loan=loan, emi=e, interest=interest, total=total, months=months)
    return render_template("emi.html", vehicles=vehicles, a=a, price_val=price_val, result=result, errors=errors)


# ---------------------------------------------------------------- test drive (3.2.6)
@app.route("/testdrive")
def testdrive_select():
    vehicles = q("SELECT * FROM vehicles WHERE active=1 AND stock>0 ORDER BY brand, model")
    return render_template("testdrive_select.html", vehicles=vehicles)


@app.route("/testdrive/<int:vid>", methods=["GET", "POST"])
@login_required
def testdrive(vid):
    v = get_vehicle(vid)
    if v["stock"] <= 0:
        flash("This vehicle is not available for a test drive right now.", "error")
        return redirect(url_for("vehicle", vid=vid))
    if request.method == "POST":
        d, slot, contact = (request.form.get(k, "").strip() for k in ("date", "slot", "contact"))
        errors = {}
        try:
            when = datetime.strptime(d, "%Y-%m-%d").date()
            if when < date.today():
                errors["date"] = "Choose today or a future date."
        except ValueError:
            errors["date"] = "Choose a valid date."
        if slot not in SLOTS:
            errors["slot"] = "Choose a time slot."
        if not re.fullmatch(r"[6-9]\d{9}", contact):
            errors["contact"] = "Enter a valid 10-digit contact number."
        if not errors and q("SELECT 1 FROM test_drives WHERE vehicle_id=? AND date=? AND slot=? AND status!='Cancelled'",
                            (vid, d, slot), one=True):
            errors["slot"] = "That slot is already booked. Choose another slot."
        if errors:
            for e in errors.values():
                flash(e, "error")
            return render_template("testdrive.html", v=v, slots=SLOTS, f=request.form, errors=errors, today=date.today()), 400
        tid = run("INSERT INTO test_drives(user_id,vehicle_id,date,slot,contact,created) VALUES(?,?,?,?,?,?)",
                  (g.user["id"], vid, d, slot, contact, now()))
        notify(g.user["id"], f"Test drive {tdid_fmt(tid)} booked for {v['brand']} {v['model']} on {d}, {slot}.")
        flash(f"Test drive booked. Your booking ID is {tdid_fmt(tid)}.", "success")
        return redirect(url_for("my_testdrives"))
    return render_template("testdrive.html", v=v, slots=SLOTS, f={"contact": g.user["mobile"]}, errors={}, today=date.today())


@app.route("/testdrives")
@login_required
def my_testdrives():
    rows = q("SELECT t.*, v.brand, v.model FROM test_drives t JOIN vehicles v ON v.id=t.vehicle_id "
             "WHERE t.user_id=? ORDER BY t.id DESC", (g.user["id"],))
    return render_template("testdrives.html", rows=rows)


@app.route("/testdrives/<int:tid>/cancel", methods=["POST"])
@login_required
def cancel_testdrive(tid):
    t = q("SELECT * FROM test_drives WHERE id=?", (tid,), one=True)
    if t is None:
        abort(404)
    if t["user_id"] != g.user["id"]:
        abort(403)
    if t["status"] in ("Scheduled", "Confirmed"):
        run("UPDATE test_drives SET status='Cancelled' WHERE id=?", (tid,))
        notify(g.user["id"], f"Test drive {tdid_fmt(tid)} was cancelled.")
        flash("Test drive cancelled.", "success")
    return redirect(url_for("my_testdrives"))


# ---------------------------------------------------------------- booking (3.2.7)
@app.route("/book/<int:vid>", methods=["GET", "POST"])
@login_required
def book(vid):
    v = get_vehicle(vid)
    if v["stock"] <= 0:
        flash("Sorry, this vehicle is out of stock.", "error")
        return redirect(url_for("vehicle", vid=vid))
    variants, colours = variant_options(v), colour_options(v)
    bookings = {n: int(round(p * BOOKING_RATE, -2)) for n, p in variants}
    if request.method == "POST":
        f = {k: request.form.get(k, "").strip() for k in ("variant", "colour", "showroom", "name", "mobile", "city")}
        price = dict(variants).get(f["variant"])
        errors = {}
        if price is None:
            errors["variant"] = "Choose an available variant."
        if f["colour"] not in colours:
            errors["colour"] = "Choose an available colour."
        if f["showroom"] not in SHOWROOMS:
            errors["showroom"] = "Choose a showroom."
        contact_msg = "Fill in your name, city and a valid 10-digit mobile number."
        if not f["name"]:
            errors["name"] = contact_msg
        if not re.fullmatch(r"[6-9]\d{9}", f["mobile"]):
            errors["mobile"] = contact_msg
        if not f["city"]:
            errors["city"] = contact_msg
        if errors:
            for e in dict.fromkeys(errors.values()):
                flash(e, "error")
            return render_template("book.html", v=v, variants=variants, bookings=bookings, colours=colours,
                                   showrooms=SHOWROOMS, f=f, errors=errors), 400
        booking = bookings[f["variant"]]
        oid = run("INSERT INTO orders(user_id,vehicle_id,variant,colour,showroom,cust_name,cust_mobile,cust_city,"
                  "amount,booking_amount,created) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                  (g.user["id"], vid, f["variant"], f["colour"], f["showroom"], f["name"], f["mobile"], f["city"],
                   price, booking, now()))
        notify(g.user["id"], f"Order {oid_fmt(oid)} placed for {v['brand']} {v['model']}. "
                             f"Pay the booking amount of {inr(booking)} to confirm.")
        return redirect(url_for("pay", oid=oid))
    return render_template("book.html", v=v, variants=variants, bookings=bookings, colours=colours, showrooms=SHOWROOMS,
                           f={"name": g.user["name"], "mobile": g.user["mobile"]}, errors={})


# ---------------------------------------------------------------- payment (3.2.8, simulated gateway)
@app.route("/pay/<int:oid>", methods=["GET", "POST"])
@login_required
def pay(oid):
    o = own_order(oid)
    if o["user_id"] != g.user["id"]:
        abort(403)
    if o["status"] == "Cancelled":
        flash("This order has been cancelled.", "error")
        return redirect(url_for("order", oid=oid))
    if o["payment_status"] == "Paid":
        flash("This order is already paid.", "error")
        return redirect(url_for("order", oid=oid))
    if request.method == "POST":
        method, f = request.form.get("method", ""), request.form
        detail, errors = "", {}
        if method == "UPI":
            upi = f.get("upi", "").strip()
            detail = upi
            if not re.fullmatch(r"[\w.\-]{2,}@[A-Za-z]{2,}", upi):
                errors["upi"] = "Enter a valid UPI ID, for example name@bank."
        elif method == "Card":
            num = re.sub(r"\s", "", f.get("card", ""))
            card_msg = "Enter a 16-digit card number and a 3-digit CVV."
            if not (num.isdigit() and len(num) == 16):
                errors["card"] = card_msg
            if not re.fullmatch(r"\d{3}", f.get("cvv", "")):
                errors["cvv"] = card_msg
            detail = "Card ending " + num[-4:]
        elif method == "Net banking":
            detail = f.get("bank", "")
            if detail not in BANKS:
                errors["bank"] = "Choose a bank."
        else:
            errors["method"] = "Choose a payment method."
        if errors:
            for e in dict.fromkeys(errors.values()):
                flash(e, "error")
            return render_template("pay.html", o=o, banks=BANKS, method=method, f=f, errors=errors), 400
        stock = q("SELECT stock FROM vehicles WHERE id=?", (o["vehicle_id"],), one=True)["stock"]
        status, reason = "Success", ""
        if stock <= 0:
            status, reason = "Failed", "Vehicle went out of stock"
        elif detail.endswith("0000"):
            status, reason = "Failed", "Insufficient funds"
        elif detail.endswith("9999"):
            status, reason = "Failed", "Payment gateway failure"
        txn = "TXN" + "".join(random.choices("0123456789", k=10))
        run("INSERT INTO payments(order_id,method,detail,txn_id,amount,status,reason,created) VALUES(?,?,?,?,?,?,?,?)",
            (oid, method, detail, txn, o["booking_amount"], status, reason, now()))
        if status == "Success":
            run("UPDATE orders SET payment_status='Paid', status='Confirmed' WHERE id=?", (oid,))
            run("UPDATE vehicles SET stock=stock-1 WHERE id=?", (o["vehicle_id"],))
            notify(g.user["id"], f"Payment of {inr(o['booking_amount'])} received (transaction {txn}). "
                                 f"Order {oid_fmt(oid)} is confirmed.")
            flash(f"Payment successful. Transaction ID {txn}.", "success")
            return redirect(url_for("order", oid=oid))
        notify(g.user["id"], f"Payment for order {oid_fmt(oid)} failed: {reason}. You can try again.")
        flash(f"Payment failed: {reason}. You were not charged. Try again.", "error")
        return render_template("pay.html", o=o, banks=BANKS, method=method, f=f, errors={}), 402
    return render_template("pay.html", o=o, banks=BANKS, method="UPI", f={}, errors={})


# ---------------------------------------------------------------- orders & invoice (3.2.9)
@app.route("/orders")
@login_required
def orders():
    rows = q("SELECT o.*, v.brand, v.model FROM orders o JOIN vehicles v ON v.id=o.vehicle_id "
             "WHERE o.user_id=? ORDER BY o.id DESC", (g.user["id"],))
    return render_template("orders.html", rows=rows)


@app.route("/orders/<int:oid>")
@login_required
def order(oid):
    o = own_order(oid)
    pays = q("SELECT * FROM payments WHERE order_id=? ORDER BY id DESC", (oid,))
    return render_template("order.html", o=o, pays=pays, statuses=STATUSES)


@app.route("/orders/<int:oid>/invoice")
@login_required
def invoice(oid):
    o = own_order(oid)
    p = q("SELECT * FROM payments WHERE order_id=? AND status='Success'", (oid,), one=True)
    if o["payment_status"] != "Paid" or p is None:
        flash("Invoice not yet generated. It is available after the booking payment.", "error")
        return redirect(url_for("order", oid=oid))
    return render_template("invoice.html", o=o, p=p)


@app.route("/orders/<int:oid>/cancel", methods=["POST"])
@login_required
def cancel_order(oid):
    o = own_order(oid)
    if o["user_id"] != g.user["id"]:
        abort(403)
    if o["payment_status"] == "Paid":
        flash("Paid orders cannot be cancelled online. Contact the dealership.", "error")
        return redirect(url_for("order", oid=oid))
    if o["status"] != "Cancelled":
        run("UPDATE orders SET status='Cancelled' WHERE id=?", (oid,))
        notify(g.user["id"], f"Payment cancelled for order {oid_fmt(oid)}. Your booking has been cancelled.")
        flash(f"Payment cancelled. Order {oid_fmt(oid)} has been cancelled.", "success")
    return redirect(url_for("orders"))


# ---------------------------------------------------------------- notifications (3.2.11)
@app.route("/notifications")
@login_required
def notifications():
    rows = q("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC", (g.user["id"],))
    run("UPDATE notifications SET is_read=1 WHERE user_id=?", (g.user["id"],))
    return render_template("notifications.html", rows=rows)


# ---------------------------------------------------------------- admin: inventory (3.2.10)
@app.route("/admin")
@admin_required
def admin_dashboard():
    c = lambda sql: q(sql, one=True)[0] or 0
    stats = dict(
        vehicles=c("SELECT COUNT(*) FROM vehicles WHERE active=1"),
        units=c("SELECT SUM(stock) FROM vehicles WHERE active=1"),
        orders=c("SELECT COUNT(*) FROM orders"),
        revenue=c("SELECT SUM(amount) FROM payments WHERE status='Success'"),
        drives=c("SELECT COUNT(*) FROM test_drives WHERE status='Scheduled'"),
        low=q("SELECT brand, model, stock FROM vehicles WHERE active=1 AND stock<=2 ORDER BY stock"))
    return render_template("admin_dashboard.html", s=stats)


@app.route("/admin/vehicles")
@admin_required
def admin_vehicles():
    return render_template("admin_vehicles.html", rows=q("SELECT * FROM vehicles ORDER BY active DESC, brand, model"))


def read_vehicle_form(vid=None):
    f = request.form
    d = {k: f.get(k, "").strip() for k in ("brand", "model", "type", "fuel", "transmission", "mileage", "engine",
                                            "power", "color", "image", "variants", "colours", "description")}
    price, stock, seats = to_num(f.get("price"), int), to_num(f.get("stock"), int), to_num(f.get("seats"), int)
    d.update(price=price, stock=stock, seats=seats, active=1 if f.get("active") else 0)
    raw = {**d, "price": f.get("price", "").strip(), "stock": f.get("stock", "").strip(),
           "seats": f.get("seats", "").strip()}
    errors = {}
    req_msg = "Brand, model, type, fuel and transmission are required."
    for k in ("brand", "model", "type", "fuel", "transmission"):
        if not d[k]:
            errors[k] = req_msg
    if price is None or price <= 0:
        errors["price"] = "Enter a valid price greater than 0."
    if stock is None or stock < 0:
        errors["stock"] = "Enter a valid stock quantity (0 or more)."
    if seats is not None and seats <= 0:
        errors["seats"] = "Seats must be positive."
    if d["image"] and not d["image"].startswith(("http://", "https://", "/static/", "static/")):
        errors["image"] = "Enter a valid image URL (http/https) or /static/images/... path."
    if not errors and q("SELECT 1 FROM vehicles WHERE lower(brand)=? AND lower(model)=? AND id!=?",
                        (d["brand"].lower(), d["model"].lower(), vid or 0), one=True):
        errors["model"] = "This vehicle is already in the catalogue."
    return d, raw, errors


COLS = ("brand", "model", "type", "fuel", "transmission", "price", "mileage", "engine", "power", "seats",
        "color", "image", "variants", "colours", "stock", "description", "active")


@app.route("/admin/vehicles/new", methods=["GET", "POST"])
@admin_required
def admin_vehicle_new():
    if request.method == "POST":
        d, raw, errors = read_vehicle_form()
        if errors:
            for e in dict.fromkeys(errors.values()):
                flash(e, "error")
            return render_template("admin_vehicle_form.html", v=raw, errors=errors, new=True), 400
        run(f"INSERT INTO vehicles({','.join(COLS)}) VALUES({','.join('?' * len(COLS))})", [d[c] for c in COLS])
        flash("Vehicle added to the catalogue.", "success")
        return redirect(url_for("admin_vehicles"))
    return render_template("admin_vehicle_form.html", v={"color": "#888888", "active": 1, "stock": 1,
                                                          "variants": "Base,Mid,Top",
                                                          "colours": "Pearl White,Midnight Black"},
                           errors={}, new=True)


@app.route("/admin/vehicles/<int:vid>/edit", methods=["GET", "POST"])
@admin_required
def admin_vehicle_edit(vid):
    v = dict(get_vehicle(vid, active_only=False))
    if request.method == "POST":
        d, raw, errors = read_vehicle_form(vid)
        if errors:
            for e in dict.fromkeys(errors.values()):
                flash(e, "error")
            return render_template("admin_vehicle_form.html", v=raw, errors=errors, new=False, vid=vid), 400
        run("UPDATE vehicles SET " + ",".join(f"{c}=?" for c in COLS) + " WHERE id=?", [d[c] for c in COLS] + [vid])
        flash("Vehicle updated.", "success")
        return redirect(url_for("admin_vehicles"))
    return render_template("admin_vehicle_form.html", v=v, errors={}, new=False, vid=vid)


@app.route("/admin/vehicles/<int:vid>/toggle", methods=["POST"])
@admin_required
def admin_vehicle_toggle(vid):
    v = get_vehicle(vid, active_only=False)
    run("UPDATE vehicles SET active=? WHERE id=?", (0 if v["active"] else 1, vid))
    flash("Vehicle " + ("deactivated." if v["active"] else "activated."), "success")
    return redirect(url_for("admin_vehicles"))


@app.route("/admin/orders", methods=["GET", "POST"])
@admin_required
def admin_orders():
    if request.method == "POST":
        o = q("SELECT * FROM orders WHERE id=?", (request.form.get("order_id", type=int),), one=True)
        status = request.form.get("status")
        if o is None or status not in STATUSES:
            flash("Invalid order or status.", "error")
        elif o["status"] == "Cancelled":
            flash("Cancelled orders cannot be updated.", "error")
        elif o["payment_status"] != "Paid" and status != "Placed":
            flash("Payment is pending, so this order cannot move past 'Placed'.", "error")
        else:
            run("UPDATE orders SET status=? WHERE id=?", (status, o["id"]))
            notify(o["user_id"], f"Order {oid_fmt(o['id'])} is now: {status}.")
            flash(f"Order {oid_fmt(o['id'])} set to {status}.", "success")
        return redirect(url_for("admin_orders"))
    rows = q("SELECT o.*, v.brand, v.model, u.name uname FROM orders o JOIN vehicles v ON v.id=o.vehicle_id "
             "JOIN users u ON u.id=o.user_id ORDER BY o.id DESC")
    return render_template("admin_orders.html", rows=rows, statuses=STATUSES)


@app.route("/admin/testdrives", methods=["GET", "POST"])
@admin_required
def admin_testdrives():
    if request.method == "POST":
        t = q("SELECT * FROM test_drives WHERE id=?", (request.form.get("tid", type=int),), one=True)
        status = request.form.get("status")
        if t is None or status not in TD_STATUSES:
            flash("Invalid test drive or status.", "error")
        else:
            run("UPDATE test_drives SET status=? WHERE id=?", (status, t["id"]))
            notify(t["user_id"], f"Test drive {tdid_fmt(t['id'])} is now: {status}.")
            flash("Test drive updated.", "success")
        return redirect(url_for("admin_testdrives"))
    rows = q("SELECT t.*, v.brand, v.model, u.name uname FROM test_drives t JOIN vehicles v ON v.id=t.vehicle_id "
             "JOIN users u ON u.id=t.user_id ORDER BY t.date, t.slot")
    return render_template("admin_testdrives.html", rows=rows, statuses=TD_STATUSES)


# ---------------------------------------------------------------- errors
@app.errorhandler(403)
def e403(_):
    return render_template("error.html", code=403, msg="You do not have access to this page."), 403


@app.errorhandler(404)
def e404(_):
    return render_template("error.html", code=404, msg="We could not find what you were looking for."), 404


init_db()

if __name__ == "__main__":
    app.run(debug=True)

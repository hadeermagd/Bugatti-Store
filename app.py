
"""Bugatti Store - Flask website on top of the bugatti_store MySQL database."""
import os
from decimal import Decimal, InvalidOperation
from functools import wraps

import mysql.connector
from flask import (
    Flask, abort, flash, g, redirect, render_template, request,
    session, url_for
)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-me-in-production")

DB_CONFIG = dict(
    host="localhost",
    user="root",
    password="hadeer@2642005",
    database="bugatti_store",
)

PAYMENTS = ["card", "cash", "bank_transfer"]


# ---------------------------------------------------------------- helpers
def db():
    if "db" not in g:
        g.db = mysql.connector.connect(autocommit=True, **DB_CONFIG)
    return g.db


@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def q(sql, args=(), one=False):
    cur = db().cursor(dictionary=True)
    try:
        cur.execute(sql, args)
        rows = cur.fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        cur.close()


def run(sql, args=()):
    cur = db().cursor()
    try:
        cur.execute(sql, args)
        return cur.lastrowid
    finally:
        cur.close()


@app.template_filter("money")
def money(v):
    return "{:,.2f}".format(v or 0)


def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if "uid" not in session:
            flash("Please log in first.", "err")
            return redirect(url_for("login"))
        return f(*a, **k)
    return w


def role_required(role):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if "uid" not in session:
                flash("Please log in first.", "err")
                return redirect(url_for("login"))
            if session.get("role") != role:
                abort(403)
            return f(*a, **k)
        return w
    return deco


admin_required = role_required("admin")
customer_required = role_required("customer")


# ---------------------------------------------------------------- account
@app.route("/")
def welcome():
    return render_template("welcome.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        if len(f["password"]) < 6:
            flash("Password must be at least 6 characters.", "err")
            return render_template("register.html")

        try:
            run(
                "INSERT INTO users "
                "(full_name,email,password_hash,phone,address) "
                "VALUES (%s,%s,%s,%s,%s)",
                (
                    f["full_name"].strip(),
                    f["email"].strip().lower(),
                    generate_password_hash(f["password"]),
                    f["phone"],
                    f["address"],
                ),
            )
        except mysql.connector.IntegrityError:
            flash("This email is already registered.", "err")
            return render_template("register.html")

        flash("Account created. You can log in now.", "ok")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = q(
            "SELECT * FROM users WHERE email=%s",
            (request.form["email"].strip().lower(),),
            one=True,
        )
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            session.clear()
            session.update(
                uid=u["user_id"],
                name=u["full_name"],
                role=u["role"],
            )
            return redirect(
                url_for("admin_home" if u["role"] == "admin" else "shop")
            )

        flash("Wrong email or password.", "err")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("welcome"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        f = request.form

        run(
            "UPDATE users SET full_name=%s, phone=%s, address=%s "
            "WHERE user_id=%s",
            (
                f["full_name"].strip(),
                f["phone"],
                f["address"],
                session["uid"],
            ),
        )

        if f.get("password"):
            if len(f["password"]) < 6:
                flash("Password must be at least 6 characters.", "err")
                return redirect(url_for("profile"))

            run(
                "UPDATE users SET password_hash=%s WHERE user_id=%s",
                (generate_password_hash(f["password"]), session["uid"]),
            )

        session["name"] = f["full_name"].strip()
        flash("Profile updated.", "ok")
        return redirect(url_for("profile"))

    return render_template(
        "profile.html",
        u=q(
            "SELECT * FROM users WHERE user_id=%s",
            (session["uid"],),
            one=True,
        ),
    )


# ---------------------------------------------------------------- shop

@app.route("/shop")
def shop():
    s = request.args.get("q", "").strip()
    cat = request.args.get("category", "")
    typ = request.args.get("type", "")

    sql = ("SELECT p.*, c.name AS category, "
           "c.product_type AS product_type FROM products p "
           "JOIN categories c ON c.category_id = p.category_id "
           "WHERE 1=1")

    args = []

    if session.get("role") != "admin":
        sql += " AND p.is_active = TRUE"

    if s:
        sql += " AND (p.name LIKE %s OR p.description LIKE %s)"
        args += [f"%{s}%", f"%{s}%"]

    if cat:
        sql += " AND p.category_id = %s"
        args.append(cat)

    if typ:
        sql += " AND c.product_type = %s"
        args.append(typ)

    sql += " ORDER BY c.product_type, p.price DESC"

    return render_template(
        "shop.html",
        products=q(sql, args),
        q=s,
        cat=cat,
        typ=typ,
        categories=q("SELECT * FROM categories ORDER BY name")
    )



# ---------------------------------------------------------------- cart
@app.route("/cart")
@customer_required
def cart():
    items = q(
        "SELECT ci.product_id, ci.quantity, p.name, p.price, "
        "p.stock_quantity, ci.quantity*p.price AS line "
        "FROM cart_items ci "
        "JOIN products p ON p.product_id = ci.product_id "
        "WHERE ci.user_id=%s",
        (session["uid"],),
    )

    return render_template(
        "cart.html",
        items=items,
        total=sum(i["line"] for i in items),
        payments=PAYMENTS,
    )


@app.route("/cart/add", methods=["POST"])
@customer_required
def cart_add():
    pid = int(request.form["product_id"])
    qty = int(request.form["quantity"])

    p = q(
        "SELECT stock_quantity, is_active FROM products WHERE product_id=%s",
        (pid,),
        one=True,
    )
    have = q(
        "SELECT quantity FROM cart_items "
        "WHERE user_id=%s AND product_id=%s",
        (session["uid"], pid),
        one=True,
    )

    wanted = qty + (have["quantity"] if have else 0)

    if not p or not p["is_active"] or qty < 1:
        flash("Product not available.", "err")
    elif wanted > p["stock_quantity"]:
        flash(f"Only {p['stock_quantity']} in stock.", "err")
    else:
        run(
            "INSERT INTO cart_items (user_id,product_id,quantity) "
            "VALUES (%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE quantity=%s",
            (session["uid"], pid, wanted, wanted),
        )
        flash("Added to cart.", "ok")

    return redirect(request.referrer or url_for("shop"))


@app.route("/cart/update", methods=["POST"])
@customer_required
def cart_update():
    pid = int(request.form["product_id"])
    qty = int(request.form["quantity"])

    stock = q(
        "SELECT stock_quantity FROM products WHERE product_id=%s",
        (pid,),
        one=True,
    )

    if qty < 1 or not stock or qty > stock["stock_quantity"]:
        flash("Invalid quantity.", "err")
    else:
        run(
            "UPDATE cart_items SET quantity=%s "
            "WHERE user_id=%s AND product_id=%s",
            (qty, session["uid"], pid),
        )

    return redirect(url_for("cart"))


@app.route("/cart/remove", methods=["POST"])
@customer_required
def cart_remove():
    run(
        "DELETE FROM cart_items WHERE user_id=%s AND product_id=%s",
        (session["uid"], int(request.form["product_id"])),
    )
    return redirect(url_for("cart"))


# ---------------------------------------------------------------- checkout
@app.route("/checkout", methods=["POST"])
@customer_required
def checkout():
    code = request.form.get("promo", "").strip() or None
    pay = request.form.get("payment", "card")

    if pay not in PAYMENTS:
        abort(400)

    cur = db().cursor()

    try:
        cur.callproc("sp_checkout", (session["uid"], code, pay))
        oid = None

        for r in cur.stored_results():
            result = r.fetchone()
            if result:
                oid = result[0]

        flash(f"Order #{oid} placed successfully. Thank you!", "ok")
        return redirect(url_for("orders"))

    except mysql.connector.Error as e:
        flash(e.msg, "err")
        return redirect(url_for("cart"))

    finally:
        cur.close()


@app.route("/orders")
@customer_required
def orders():
    os_ = q(
        "SELECT o.*, pc.code FROM orders o "
        "LEFT JOIN promo_codes pc ON pc.promo_id=o.promo_id "
        "WHERE o.user_id=%s ORDER BY o.order_id DESC",
        (session["uid"],),
    )

    items = q(
        "SELECT oi.*, p.name FROM order_items oi "
        "JOIN products p ON p.product_id=oi.product_id "
        "JOIN orders o ON o.order_id=oi.order_id "
        "WHERE o.user_id=%s",
        (session["uid"],),
    )

    for o in os_:
        o["items"] = [
            i for i in items if i["order_id"] == o["order_id"]
        ]

    return render_template("orders.html", orders=os_)


# ---------------------------------------------------------------- admin
@app.route("/admin")
@admin_required
def admin_home():
    stats = q(
        "SELECT "
        "(SELECT COUNT(*) FROM v_low_stock) AS low, "
        "(SELECT COUNT(*) FROM supplier_orders WHERE status='pending') AS pending, "
        "(SELECT COUNT(*) FROM orders WHERE DATE(order_date)=CURDATE()) AS today, "
        "(SELECT COALESCE(SUM(total_amount),0) FROM orders "
        "WHERE status<>'cancelled') AS revenue",
        one=True,
    )
    return render_template("admin_home.html", s=stats)


# ---------------------------------------------------------------- products
def _lookups():
    return dict(
        categories=q("SELECT * FROM categories ORDER BY name"),
        suppliers=q("SELECT * FROM suppliers ORDER BY name"),
    )


@app.route("/admin/products")
@admin_required
def admin_products():
    rows = q(
        "SELECT p.*, c.name AS category, c.product_type, "
        "s.name AS supplier "
        "FROM products p "
        "JOIN categories c ON c.category_id=p.category_id "
        "JOIN suppliers s ON s.supplier_id=p.supplier_id "
        "ORDER BY p.product_id"
    )
    return render_template("admin_products.html", products=rows)


def _save_product(pid=None):
    f = request.form

    try:
        vals = (
            f["name"].strip(),
            int(f["category_id"]),
            int(f["supplier_id"]),
            Decimal(f["price"]),
            int(f["reorder_level"]),
            f.get("description", "").strip(),
            1 if f.get("is_active") else 0,
        )

        if pid is None:
            run(
                "INSERT INTO products "
                "(name,category_id,supplier_id,price,reorder_level,"
                "description,is_active,stock_quantity) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                vals + (int(f["stock_quantity"]),),
            )
        else:
            run(
                "UPDATE products SET name=%s,category_id=%s,supplier_id=%s,"
                "price=%s,reorder_level=%s,description=%s,is_active=%s "
                "WHERE product_id=%s",
                vals + (pid,),
            )

        flash("Product saved.", "ok")
        return True

    except (ValueError, InvalidOperation, KeyError):
        flash("Please check the numbers you entered.", "err")

    except mysql.connector.Error as e:
        flash(e.msg, "err")

    return False


@app.route("/admin/products/new", methods=["GET", "POST"])
@admin_required
def product_new():
    if request.method == "POST" and _save_product():
        return redirect(url_for("admin_products"))

    return render_template(
        "product_form.html",
        p=None,
        **_lookups(),
    )


@app.route("/admin/products/<int:pid>/edit", methods=["GET", "POST"])
@admin_required
def product_edit(pid):
    if request.method == "POST" and _save_product(pid):
        return redirect(url_for("admin_products"))

    p = q(
        "SELECT * FROM products WHERE product_id=%s",
        (pid,),
        one=True,
    ) or abort(404)

    return render_template(
        "product_form.html",
        p=p,
        **_lookups(),
    )


# ---------------------------------------------------------------- stock
@app.route("/admin/stock")
@admin_required
def admin_stock():
    rows = q(
        "SELECT p.*, s.name AS supplier FROM products p "
        "JOIN suppliers s ON s.supplier_id=p.supplier_id "
        "ORDER BY (p.stock_quantity <= p.reorder_level) DESC, "
        "p.stock_quantity"
    )
    return render_template("admin_stock.html", products=rows)


@app.route("/admin/stock/reorder", methods=["POST"])
@admin_required
def reorder():
    conn = db()

    try:
        pid = int(request.form["product_id"])
        qty = int(request.form["quantity"])
        cost = Decimal(request.form["unit_cost"])

        p = q(
            "SELECT supplier_id FROM products WHERE product_id=%s",
            (pid,),
            one=True,
        ) or abort(404)

        conn.start_transaction()

        so = run(
            "INSERT INTO supplier_orders (supplier_id) VALUES (%s)",
            (p["supplier_id"],),
        )

        run(
            "INSERT INTO supplier_order_items "
            "(so_id,product_id,quantity,unit_cost) "
            "VALUES (%s,%s,%s,%s)",
            (so, pid, qty, cost),
        )

        conn.commit()
        flash(f"Supplier order #{so} created.", "ok")

    except (ValueError, InvalidOperation):
        flash("Please check the numbers you entered.", "err")

    except mysql.connector.Error as e:
        conn.rollback()
        flash(e.msg, "err")

    return redirect(url_for("admin_stock"))


@app.route("/admin/supplier-orders")
@admin_required
def supplier_orders():
    rows = q(
        "SELECT so.so_id, s.name AS supplier, so.status, "
        "so.order_date, so.received_at, "
        "GROUP_CONCAT(CONCAT(p.name,' x',i.quantity) SEPARATOR ', ') AS items, "
        "SUM(i.quantity*i.unit_cost) AS total "
        "FROM supplier_orders so "
        "JOIN suppliers s ON s.supplier_id=so.supplier_id "
        "JOIN supplier_order_items i ON i.so_id=so.so_id "
        "JOIN products p ON p.product_id=i.product_id "
        "GROUP BY so.so_id, s.name, so.status, so.order_date, so.received_at "
        "ORDER BY so.status='pending' DESC, so.so_id DESC"
    )
    return render_template("admin_supplier_orders.html", orders=rows)


@app.route("/admin/supplier-orders/<int:so_id>/confirm", methods=["POST"])
@admin_required
def supplier_confirm(so_id):
    try:
        run(
            "UPDATE supplier_orders SET status='received' WHERE so_id=%s",
            (so_id,),
        )
        flash(f"Supplier order #{so_id} received. Stock updated.", "ok")

    except mysql.connector.Error as e:
        flash(e.msg, "err")

    return redirect(url_for("supplier_orders"))


# ---------------------------------------------------------------- promo codes
@app.route("/admin/promos", methods=["GET", "POST"])
@admin_required
def promos():
    if request.method == "POST":
        f = request.form

        try:
            if f["action"] == "create":
                run(
                    "INSERT INTO promo_codes "
                    "(code,discount_percent,expiry_date,max_uses) "
                    "VALUES (%s,%s,%s,%s)",
                    (
                        f["code"].strip().upper(),
                        Decimal(f["discount_percent"]),
                        f["expiry_date"],
                        int(f["max_uses"]),
                    ),
                )
            else:
                run(
                    "UPDATE promo_codes SET expiry_date=%s, "
                    "max_uses=%s, is_active=%s WHERE promo_id=%s",
                    (
                        f["expiry_date"],
                        int(f["max_uses"]),
                        1 if f.get("is_active") else 0,
                        int(f["promo_id"]),
                    ),
                )

            flash("Promo code saved.", "ok")

        except (ValueError, InvalidOperation, KeyError):
            flash("Please check the values you entered.", "err")

        except mysql.connector.Error as e:
            flash("Could not save: " + e.msg, "err")

        return redirect(url_for("promos"))

    return render_template(
        "admin_promos.html",
        promos=q("SELECT * FROM promo_codes ORDER BY promo_id DESC"),
    )


# ---------------------------------------------------------------- reports
@app.route("/admin/reports")
@admin_required
def reports():
    return render_template(
        "admin_reports.html",
        daily=q("SELECT * FROM v_daily_sales ORDER BY sale_date DESC LIMIT 30"),
        customers=q("SELECT * FROM v_top_customers LIMIT 10"),
        sellers=q("SELECT * FROM v_best_sellers LIMIT 10"),
        pending=q("SELECT * FROM v_pending_supplier_orders"),
        promo=q("SELECT * FROM v_promo_usage"),
    )


@app.errorhandler(403)
def forbidden(_):
    return render_template(
        "message.html",
        msg="You do not have access to this page.",
    ), 403


if __name__ == "__main__":
    app.run(debug=True)

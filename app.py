
import os
import io
from datetime import date
from decimal import Decimal, InvalidOperation
from getpass import getpass

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, send_file
)

from flask_sqlalchemy import SQLAlchemy

from flask_login import (
    LoginManager, UserMixin, login_user,
    logout_user, login_required
)

from werkzeug.security import (
    generate_password_hash, check_password_hash
)

from openpyxl import Workbook, load_workbook


# ==========================================
# FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY",
    "local-development-secret-change-before-deployment"
)

database_url = os.getenv(
    "DATABASE_URL",
    "sqlite:///jewellery_erp.db"
)

# Render PostgreSQL URL support

if database_url.startswith("postgres://"):
    database_url = database_url.replace(
        "postgres://",
        "postgresql+psycopg://",
        1
    )

elif database_url.startswith("postgresql://"):
    database_url = database_url.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1
    )

app.config["SQLALCHEMY_DATABASE_URI"] = database_url

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


db = SQLAlchemy(app)


# ==========================================
# LOGIN CONFIGURATION
# ==========================================

login_manager = LoginManager(app)

login_manager.login_view = "login"

login_manager.login_message = "Please login first."


# ==========================================
# DATABASE MODELS
# ==========================================

class User(UserMixin, db.Model):

    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    username = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        default="user"
    )


class Customer(db.Model):

    __tablename__ = "customers"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    phone = db.Column(
        db.String(20)
    )

    address = db.Column(
        db.String(255)
    )


class Item(db.Model):

    __tablename__ = "items"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    item_code = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    item_name = db.Column(
        db.String(100),
        nullable=False
    )

    metal = db.Column(
        db.String(30)
    )

    purity = db.Column(
        db.String(20)
    )

    net_weight = db.Column(
        db.Numeric(10, 3)
    )

    stock_qty = db.Column(
        db.Integer,
        default=0
    )


class Sale(db.Model):

    __tablename__ = "sales"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    invoice_no = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    customer_name = db.Column(
        db.String(100)
    )

    item_name = db.Column(
        db.String(100)
    )

    quantity = db.Column(
        db.Integer
    )

    total_amount = db.Column(
        db.Numeric(12, 2)
    )

    sale_date = db.Column(
        db.Date
    )


# ==========================================
# LOGIN USER LOADER
# ==========================================

@login_manager.user_loader
def load_user(user_id):

    return db.session.get(
        User,
        int(user_id)
    )


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        user = User.query.filter_by(
            username=username
        ).first()

        if user and check_password_hash(
            user.password,
            password
        ):

            login_user(user)

            return redirect(
                url_for("dashboard")
            )

        flash("Invalid username or password.")

    return render_template("login.html")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(
        url_for("login")
    )


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/")
@login_required
def dashboard():

    return render_template(
        "dashboard.html",

        customers=Customer.query.count(),

        items=Item.query.count(),

        sales=Sale.query.count()
    )


# ==========================================
# CUSTOMER MASTER
# ==========================================

@app.route("/customers", methods=["GET", "POST"])
@login_required
def customers():

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        if not name:

            flash("Customer name is required.")

            return redirect(
                url_for("customers")
            )

        customer = Customer(

            name=name,

            phone=request.form.get(
                "phone", ""
            ).strip(),

            address=request.form.get(
                "address", ""
            ).strip()
        )

        db.session.add(customer)

        db.session.commit()

        flash("Customer saved successfully!")

        return redirect(
            url_for("customers")
        )

    records = Customer.query.order_by(
        Customer.id.desc()
    ).all()

    return render_template(
        "customers.html",
        records=records
    )


# ==========================================
# ITEM MASTER
# ==========================================

@app.route("/items", methods=["GET", "POST"])
@login_required
def items():

    if request.method == "POST":

        try:

            item = Item(

                item_code=request.form[
                    "item_code"
                ].strip(),

                item_name=request.form[
                    "item_name"
                ].strip(),

                metal=request.form.get(
                    "metal", ""
                ).strip(),

                purity=request.form.get(
                    "purity", ""
                ).strip(),

                net_weight=Decimal(
                    request.form["net_weight"]
                ),

                stock_qty=int(
                    request.form["stock_qty"]
                )
            )

            if not item.item_code or not item.item_name:
                raise ValueError()

            if item.net_weight < 0 or item.stock_qty < 0:
                raise ValueError()

            db.session.add(item)

            db.session.commit()

            flash("Item saved successfully!")

        except Exception:

            db.session.rollback()

            flash(
                "Error: Check item code and entered values."
            )

        return redirect(
            url_for("items")
        )

    records = Item.query.order_by(
        Item.id.desc()
    ).all()

    return render_template(
        "items.html",
        records=records
    )


# ==========================================
# SALES ENTRY
# ==========================================

@app.route("/sales", methods=["GET", "POST"])
@login_required
def sales():

    if request.method == "POST":

        try:

            item = db.session.get(
                Item,
                int(request.form["item_id"])
            )

            quantity = int(
                request.form["quantity"]
            )

            amount = Decimal(
                request.form["total_amount"]
            )

            invoice_no = request.form[
                "invoice_no"
            ].strip()

            customer_name = request.form[
                "customer_name"
            ].strip()

            if item is None:
                raise ValueError()

            if quantity < 1 or amount < 0:
                raise ValueError()

            if not invoice_no or not customer_name:
                raise ValueError()

            if item.stock_qty < quantity:

                flash("Insufficient stock!")

                return redirect(
                    url_for("sales")
                )

            sale = Sale(

                invoice_no=invoice_no,

                customer_name=customer_name,

                item_name=item.item_name,

                quantity=quantity,

                total_amount=amount,

                sale_date=date.today()
            )

            item.stock_qty -= quantity

            db.session.add(sale)

            db.session.commit()

            flash(
                "Sale saved and stock updated!"
            )

        except Exception:

            db.session.rollback()

            flash(
                "Error saving sale. Check entered values."
            )

        return redirect(
            url_for("sales")
        )

    records = Sale.query.order_by(
        Sale.id.desc()
    ).all()

    items_list = Item.query.filter(
        Item.stock_qty > 0
    ).all()

    return render_template(
        "sales.html",
        records=records,
        items=items_list
    )


# ==========================================
# CUSTOMER EXCEL IMPORT
# ==========================================

@app.route("/import/customers", methods=["POST"])
@login_required
def import_customers():

    file = request.files.get("file")

    if not file or not file.filename.lower().endswith(".xlsx"):

        flash("Please select a valid XLSX file.")

        return redirect(
            url_for("customers")
        )

    workbook = None

    try:

        workbook = load_workbook(
            file,
            data_only=True,
            read_only=True
        )

        sheet = workbook.active

        rows = sheet.iter_rows(
            values_only=True
        )

        headers = next(rows, None)

        if not headers:
            raise ValueError("Excel file is empty.")

        headers = [
            str(value).strip().lower()
            if value is not None else ""
            for value in headers
        ]

        required = [
            "name",
            "phone",
            "address"
        ]

        if not all(
            h in headers for h in required
        ):

            raise ValueError(
                "Required columns: Name, Phone, Address."
            )

        columns = {
            h: headers.index(h)
            for h in required
        }

        imported = 0
        skipped = 0

        for row in rows:

            name = (
                row[columns["name"]]
                if len(row) > columns["name"]
                else None
            )

            if not name or not str(name).strip():

                skipped += 1

                continue

            customer = Customer(

                name=str(name).strip(),

                phone=str(
                    row[columns["phone"]] or ""
                ).strip(),

                address=str(
                    row[columns["address"]] or ""
                ).strip()
            )

            db.session.add(customer)

            imported += 1

        db.session.commit()

        flash(
            f"Customers imported: {imported}. Skipped: {skipped}."
        )

    except Exception as e:

        db.session.rollback()

        flash(
            f"Customer import failed: {e}"
        )

    finally:

        if workbook:
            workbook.close()

    return redirect(
        url_for("customers")
    )


# ==========================================
# ITEM EXCEL IMPORT
# ==========================================

@app.route("/import/items", methods=["POST"])
@login_required
def import_items():

    file = request.files.get("file")

    if not file or not file.filename.lower().endswith(".xlsx"):

        flash("Please select a valid XLSX file.")

        return redirect(
            url_for("items")
        )

    workbook = None

    try:

        workbook = load_workbook(
            file,
            data_only=True,
            read_only=True
        )

        sheet = workbook.active

        rows = sheet.iter_rows(
            values_only=True
        )

        headers = next(rows, None)

        if not headers:
            raise ValueError("Excel file is empty.")

        headers = [
            str(value).strip().lower()
            if value is not None else ""
            for value in headers
        ]

        required = [
            "item code",
            "item name",
            "metal",
            "purity",
            "net weight",
            "stock"
        ]

        if not all(
            h in headers for h in required
        ):

            raise ValueError(
                "Required columns: Item Code, Item Name, Metal, Purity, Net Weight, Stock."
            )

        columns = {
            h: headers.index(h)
            for h in required
        }

        imported = 0
        skipped = 0

        seen_codes = set()

        for row in rows:

            def value(column):

                index = columns[column]

                return (
                    row[index]
                    if len(row) > index
                    else None
                )

            code = value("item code")

            name = value("item name")

            if not code or not name:

                skipped += 1

                continue

            code = str(code).strip()

            if (
                code in seen_codes
                or Item.query.filter_by(
                    item_code=code
                ).first()
            ):

                skipped += 1

                continue

            try:

                weight = Decimal(
                    str(value("net weight") or 0)
                )

                stock = int(
                    value("stock") or 0
                )

                if weight < 0 or stock < 0:
                    raise ValueError()

                item = Item(

                    item_code=code,

                    item_name=str(name).strip(),

                    metal=str(
                        value("metal") or ""
                    ).strip(),

                    purity=str(
                        value("purity") or ""
                    ).strip(),

                    net_weight=weight,

                    stock_qty=stock
                )

                db.session.add(item)

                seen_codes.add(code)

                imported += 1

            except (
                ValueError,
                TypeError,
                InvalidOperation
            ):

                skipped += 1

        db.session.commit()

        flash(
            f"Items imported: {imported}. Skipped: {skipped}."
        )

    except Exception as e:

        db.session.rollback()

        flash(
            f"Item import failed: {e}"
        )

    finally:

        if workbook:
            workbook.close()

    return redirect(
        url_for("items")
    )


# ==========================================
# EXCEL EXPORT
# ==========================================

@app.route("/export/<kind>")
@login_required
def export_excel(kind):

    workbook = Workbook()

    sheet = workbook.active

    if kind == "customers":

        sheet.title = "Customers"

        sheet.append([
            "ID",
            "Name",
            "Phone",
            "Address"
        ])

        for x in Customer.query.all():

            sheet.append([
                x.id,
                x.name,
                x.phone,
                x.address
            ])

        filename = "Customers.xlsx"

    elif kind == "items":

        sheet.title = "Items"

        sheet.append([
            "ID",
            "Item Code",
            "Item Name",
            "Metal",
            "Purity",
            "Net Weight",
            "Stock"
        ])

        for x in Item.query.all():

            sheet.append([
                x.id,
                x.item_code,
                x.item_name,
                x.metal,
                x.purity,
                float(x.net_weight or 0),
                x.stock_qty
            ])

        filename = "Items.xlsx"

    elif kind == "sales":

        sheet.title = "Sales"

        sheet.append([
            "Invoice",
            "Customer",
            "Item",
            "Quantity",
            "Amount",
            "Date"
        ])

        for x in Sale.query.all():

            sheet.append([
                x.invoice_no,
                x.customer_name,
                x.item_name,
                x.quantity,
                float(x.total_amount or 0),
                str(x.sale_date)
            ])

        filename = "Sales.xlsx"

    else:

        return "Report not found", 404

    # Bold heading

    for cell in sheet[1]:

        from copy import copy

        font = copy(cell.font)

        font.bold = True

        cell.font = font

    output = io.BytesIO()

    workbook.save(output)

    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database(password=None):

    db.create_all()

    admin = User.query.filter_by(
        username="admin"
    ).first()

    if not admin and password:

        admin = User(

            username="admin",

            password=generate_password_hash(
                password
            ),

            role="admin"
        )

        db.session.add(admin)

        db.session.commit()

        print("Admin account created successfully.")

    elif admin:

        print("Admin account already exists.")

    else:

        print(
            "Tables created. Set ADMIN_PASSWORD to create admin."
        )


# ==========================================
# FLASK INIT COMMAND
# ==========================================

@app.cli.command("init-db")
def init_db():

    password = os.getenv("ADMIN_PASSWORD")

    if not password:

        password = getpass(
            "Enter new admin password: "
        )

    if len(password) < 12:

        raise ValueError(
            "Admin password must be at least 12 characters."
        )

    initialize_database(password)

    print("Database initialized successfully.")


# ==========================================
# AUTOMATIC DATABASE INITIALIZATION
# ==========================================

with app.app_context():

    db.create_all()

    admin_password = os.getenv(
        "ADMIN_PASSWORD"
    )

    if admin_password:

        initialize_database(
            admin_password
        )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(

        host="0.0.0.0",

        port=int(
            os.environ.get("PORT", 5000)
        ),

        debug=False
    )

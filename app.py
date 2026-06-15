from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os
import shutil
from datetime import datetime

app = Flask(__name__)
app.secret_key = "office_supplies_secret_key"

DB_NAME = "office_supplies.db"


def get_db_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def is_logged_in():
    return "user_id" in session


def is_admin():
    return session.get("role") == "admin"


def login_required():
    if not is_logged_in():
        return redirect(url_for("login"))
    return None


def admin_required():
    if not is_logged_in():
        return redirect(url_for("login"))

    if not is_admin():
        return "Доступ запрещен. Эта функция доступна только администратору."

    return None


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        connection = get_db_connection()

        user = connection.execute("""
            SELECT *
            FROM users
            WHERE username = ? AND password = ?
        """, (username, password)).fetchone()

        connection.close()

        if user:
            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            return redirect(url_for("index"))

        error = "Неверный логин или пароль"

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def index():
    check = login_required()
    if check:
        return check

    return render_template("index.html")


@app.route("/products")
def products():
    check = login_required()
    if check:
        return check

    connection = get_db_connection()

    products_list = connection.execute("""
        SELECT 
            products.product_id,
            products.name,
            categories.name AS category_name,
            products.unit,
            products.quantity,
            products.min_quantity,
            products.price
        FROM products
        JOIN categories ON products.category_id = categories.category_id
        ORDER BY products.name
    """).fetchall()

    connection.close()

    return render_template("products.html", products=products_list)


@app.route("/add_product", methods=["GET", "POST"])
def add_product():
    check = admin_required()
    if check:
        return check

    connection = get_db_connection()

    categories = connection.execute("""
        SELECT category_id, name
        FROM categories
        ORDER BY name
    """).fetchall()

    if request.method == "POST":
        name = request.form["name"]
        category_id = request.form["category_id"]
        unit = request.form["unit"]
        quantity = request.form["quantity"]
        min_quantity = request.form["min_quantity"]
        price = request.form["price"]

        connection.execute("""
            INSERT INTO products (name, category_id, unit, quantity, min_quantity, price)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, category_id, unit, quantity, min_quantity, price))

        connection.commit()
        connection.close()

        return redirect(url_for("products"))

    connection.close()

    return render_template("add_product.html", categories=categories)


@app.route("/issue_product", methods=["GET", "POST"])
def issue_product():
    check = admin_required()
    if check:
        return check

    connection = get_db_connection()

    products = connection.execute("""
        SELECT product_id, name, quantity
        FROM products
        WHERE quantity > 0
        ORDER BY name
    """).fetchall()

    employees = connection.execute("""
        SELECT employee_id, full_name
        FROM employees
        ORDER BY full_name
    """).fetchall()

    if request.method == "POST":
        product_id = request.form["product_id"]
        employee_id = request.form["employee_id"]
        issue_date = request.form["issue_date"]
        quantity = int(request.form["quantity"])
        purpose = request.form["purpose"]

        product = connection.execute("""
            SELECT quantity
            FROM products
            WHERE product_id = ?
        """, (product_id,)).fetchone()

        if product and product["quantity"] >= quantity:
            connection.execute("""
                INSERT INTO issues (product_id, employee_id, issue_date, quantity, purpose)
                VALUES (?, ?, ?, ?, ?)
            """, (product_id, employee_id, issue_date, quantity, purpose))

            connection.execute("""
                UPDATE products
                SET quantity = quantity - ?
                WHERE product_id = ?
            """, (quantity, product_id))

            connection.commit()
            connection.close()

            return redirect(url_for("products"))

        connection.close()
        return "Недостаточно товара на складе"

    connection.close()

    return render_template(
        "issue_product.html",
        products=products,
        employees=employees
    )


@app.route("/search")
def search():
    check = login_required()
    if check:
        return check

    query = request.args.get("query", "")
    category_id = request.args.get("category_id", "")

    connection = get_db_connection()

    categories = connection.execute("""
        SELECT category_id, name
        FROM categories
        ORDER BY name
    """).fetchall()

    sql = """
        SELECT 
            products.product_id,
            products.name,
            categories.name AS category_name,
            products.unit,
            products.quantity,
            products.min_quantity,
            products.price
        FROM products
        JOIN categories ON products.category_id = categories.category_id
        WHERE products.name LIKE ?
    """

    params = [f"%{query}%"]

    if category_id:
        sql += " AND products.category_id = ?"
        params.append(category_id)

    sql += " ORDER BY products.name"

    products = connection.execute(sql, params).fetchall()
    connection.close()

    return render_template(
        "search.html",
        products=products,
        categories=categories,
        query=query,
        selected_category=category_id
    )


@app.route("/report_stock")
def report_stock():
    check = login_required()
    if check:
        return check

    connection = get_db_connection()

    products = connection.execute("""
        SELECT 
            products.name,
            categories.name AS category_name,
            products.unit,
            products.quantity,
            products.min_quantity,
            products.price,
            products.quantity * products.price AS total_value
        FROM products
        JOIN categories ON products.category_id = categories.category_id
        ORDER BY products.quantity ASC
    """).fetchall()

    connection.close()

    return render_template("report_stock.html", products=products)


@app.route("/report_issues")
def report_issues():
    check = login_required()
    if check:
        return check

    connection = get_db_connection()

    issues = connection.execute("""
        SELECT
            departments.name AS department_name,
            employees.full_name,
            products.name AS product_name,
            issues.issue_date,
            issues.quantity,
            issues.purpose
        FROM issues
        JOIN employees ON issues.employee_id = employees.employee_id
        JOIN departments ON employees.department_id = departments.department_id
        JOIN products ON issues.product_id = products.product_id
        ORDER BY departments.name, issues.issue_date DESC
    """).fetchall()

    connection.close()

    return render_template("report_issues.html", issues=issues)


@app.route("/analytics")
def analytics():
    check = login_required()
    if check:
        return check

    connection = get_db_connection()

    low_stock = connection.execute("""
        SELECT 
            products.name,
            categories.name AS category_name,
            products.quantity,
            products.min_quantity
        FROM products
        JOIN categories ON products.category_id = categories.category_id
        WHERE products.quantity < products.min_quantity
        ORDER BY products.quantity ASC
    """).fetchall()

    products_by_category = connection.execute("""
        SELECT 
            categories.name AS category_name,
            COUNT(products.product_id) AS product_count
        FROM products
        JOIN categories ON products.category_id = categories.category_id
        GROUP BY categories.name
        ORDER BY product_count DESC
    """).fetchall()

    issued_by_department = connection.execute("""
        SELECT
            departments.name AS department_name,
            SUM(issues.quantity) AS total_issued
        FROM issues
        JOIN employees ON issues.employee_id = employees.employee_id
        JOIN departments ON employees.department_id = departments.department_id
        GROUP BY departments.name
        ORDER BY total_issued DESC
    """).fetchall()

    stock_value = connection.execute("""
        SELECT
            products.name,
            products.quantity,
            products.price,
            products.quantity * products.price AS total_value
        FROM products
        ORDER BY total_value DESC
    """).fetchall()

    connection.close()

    return render_template(
        "analytics.html",
        low_stock=low_stock,
        products_by_category=products_by_category,
        issued_by_department=issued_by_department,
        stock_value=stock_value
    )


@app.route("/edit_product/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):
    check = admin_required()
    if check:
        return check

    connection = get_db_connection()

    product = connection.execute("""
        SELECT *
        FROM products
        WHERE product_id = ?
    """, (product_id,)).fetchone()

    categories = connection.execute("""
        SELECT category_id, name
        FROM categories
        ORDER BY name
    """).fetchall()

    if request.method == "POST":
        name = request.form["name"]
        category_id = request.form["category_id"]
        unit = request.form["unit"]
        quantity = request.form["quantity"]
        min_quantity = request.form["min_quantity"]
        price = request.form["price"]

        connection.execute("""
            UPDATE products
            SET name = ?, category_id = ?, unit = ?, quantity = ?, min_quantity = ?, price = ?
            WHERE product_id = ?
        """, (name, category_id, unit, quantity, min_quantity, price, product_id))

        connection.commit()
        connection.close()

        return redirect(url_for("products"))

    connection.close()

    return render_template(
        "edit_product.html",
        product=product,
        categories=categories
    )


@app.route("/delete_product/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    check = admin_required()
    if check:
        return check

    connection = get_db_connection()

    try:
        connection.execute("""
            DELETE FROM products
            WHERE product_id = ?
        """, (product_id,))

        connection.commit()

    except sqlite3.IntegrityError:
        connection.close()
        return "Нельзя удалить товар, так как он используется в поступлениях или выдачах."

    connection.close()

    return redirect(url_for("products"))
@app.route("/backup")
def backup_database():
    check = admin_required()
    if check:
        return check

    backup_folder = "backups"

    if not os.path.exists(backup_folder):
        os.makedirs(backup_folder)

    current_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_name = f"backup_{current_time}.db"
    backup_path = os.path.join(backup_folder, backup_name)

    shutil.copy(DB_NAME, backup_path)

    return render_template("backup.html", backup_name=backup_name)


if __name__ == "__main__":
    app.run(debug=True)
from flask import Flask, render_template, request, jsonify
import sqlite3

app = Flask(__name__)

# ---------------- DATABASE ----------------
def get_db():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn
def init_db():
    conn = get_db()
    c = conn.cursor()

    # SALES
    c.execute('''
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer TEXT,
        product TEXT,
        quantity INTEGER,
        total REAL,
        status TEXT,
        date TEXT
    )
    ''')

    # PAYMENTS
    c.execute('''
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer TEXT,
        amount REAL,
        date TEXT
    )
    ''')

    # EXPENSES
    c.execute('''
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT,
        amount REAL,
        date TEXT
    )
    ''')

    # WORKERS
    c.execute('''
    CREATE TABLE IF NOT EXISTS workers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT
    )
    ''')

    # WORK PAYMENTS
    c.execute('''
    CREATE TABLE IF NOT EXISTS work_payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        worker_id INTEGER,
        work TEXT,
        amount REAL,
        date TEXT
    )
    ''')

    conn.commit()
    conn.close()

# Run DB setup
init_db()


# ---------------- ROUTES ----------------



@app.route('/')
def home():
    return render_template('index.html')



@app.route('/dashboard')
def dashboard():
    conn = get_db()

    total_sales = conn.execute(
        "SELECT SUM(total) FROM sales").fetchone()[0] or 0

    total_orders = conn.execute(
        "SELECT COUNT(*) FROM sales").fetchone()[0]

    total_payments = conn.execute(
        "SELECT SUM(amount) FROM payments").fetchone()[0] or 0

    pending = total_sales - total_payments

    return jsonify({
        "sales": total_sales,
        "orders": total_orders,
        "pending": pending
    })
# ---------------- CUSTOMER ----------------
@app.route('/add_customer', methods=['POST'])
def add_customer():
    data = request.json
    conn = get_db()
    conn.execute("INSERT INTO customers (name, phone) VALUES (?, ?)",
                 (data['name'], data['phone']))
    conn.commit()
    return jsonify({"message": "Customer added"})


# ---------------- STOCK ----------------
@app.route('/add_stock', methods=['POST'])
def add_stock():
    data = request.json
    conn = get_db()
    conn.execute("INSERT INTO stock (item, quantity, cost) VALUES (?, ?, ?)",
                 (data['item'], data['quantity'], data['cost']))
    conn.commit()
    return jsonify({"message": "Stock added"})


@app.route('/get_stock')
def get_stock():
    conn = get_db()
    data = conn.execute("SELECT * FROM stock").fetchall()
    return jsonify([dict(row) for row in data])


# ---------------- SALES ----------------
@app.route('/add_sale', methods=['POST'])
def add_sale():
    data = request.json
    conn = get_db()
    conn.execute("""
        INSERT INTO sales (customer, product, quantity, total, status, date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (data['customer'], data['product'], data['quantity'],
          data['total'], data['status'], data['date']))
    conn.commit()
    
    return jsonify({"message": "Sale added"})


@app.route('/get_sales')
def get_sales():
    conn = get_db()
    data = conn.execute("SELECT * FROM sales").fetchall()
    return jsonify([dict(row) for row in data])




# ---------------- PAYMENTS ----------------
@app.route('/add_payment', methods=['POST'])
def add_payment():
    data = request.json
    conn = get_db()
    conn.execute("""
        INSERT INTO payments (customer, amount, mode, date)
        VALUES (?, ?, ?, ?)
    """, (data['customer'], data['amount'],
          data['mode'], data['date']))
    conn.commit()
    return jsonify({"message": "Payment added"})


@app.route('/get_payments')
def get_payments():
    conn = get_db()
    data = conn.execute("SELECT * FROM payments").fetchall()
    return jsonify([dict(row) for row in data])


# ---------------- EMPLOYEES ----------------
@app.route('/add_worker', methods=['POST'])
def add_worker():
    data = request.json
    conn = get_db()
    conn.execute("INSERT INTO workers (name) VALUES (?)", (data['name'],))
    conn.commit()
    return jsonify({"msg":"worker added"})

@app.route('/get_workers')
def get_workers():
    conn = get_db()
    data = conn.execute("SELECT * FROM workers").fetchall()
    return jsonify([dict(row) for row in data])

@app.route('/delete_worker/<int:id>')
def delete_worker(id):
    conn = get_db()
    conn.execute("DELETE FROM workers WHERE id=?", (id,))
    conn.commit()
    return jsonify({"msg":"deleted"})
@app.route('/add_work', methods=['POST'])
def add_work():
    data = request.json
    conn = get_db()
    conn.execute("""
        INSERT INTO work_payments (worker_id, work, amount, date)
        VALUES (?, ?, ?, ?)
    """, (data['worker_id'], data['work'], data['amount'], data['date']))
    conn.commit()
    return jsonify({"msg":"saved"})

@app.route('/get_work')
def get_work():
    conn = get_db()
    data = conn.execute("""
        SELECT workers.name, work, amount, date
        FROM work_payments
        JOIN workers ON workers.id = work_payments.worker_id
        ORDER BY work_payments.id DESC
    """).fetchall()

    return jsonify([dict(row) for row in data])

# ---------------- EXPENSE ----------------

@app.route('/add_expense', methods=['POST'])
def add_expense():
    data = request.json
    conn = get_db()
    conn.execute("""
        INSERT INTO expenses (type, amount, date)
        VALUES (?, ?, ?)
    """, (data['type'], data['amount'], data['date']))
    conn.commit()
    return jsonify({"msg":"expense saved"})

# ---------------- PROFIT & LOSS ----------------
@app.route('/profit')
def profit():
    conn = get_db()

    sales = conn.execute(
        "SELECT SUM(total) FROM sales").fetchone()[0] or 0

    expenses = conn.execute(
        "SELECT SUM(amount) FROM expenses").fetchone()[0] or 0

    salary = conn.execute(
        "SELECT SUM(salary) FROM employees").fetchone()[0] or 0

    profit = sales - (expenses + salary)

    return jsonify({
        "sales": sales,
        "expenses": expenses,
        "salary": salary,
        "profit": profit
    })

# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)


    
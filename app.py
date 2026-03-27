from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "librarysecretkey"


# DATABASE CONNECTION
def get_db_connection():
    conn = sqlite3.connect("library.db")
    conn.row_factory = sqlite3.Row
    return conn


# CREATE TABLES
def create_table():

    conn = sqlite3.connect("library.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        barcode TEXT UNIQUE,
        title TEXT,
        author TEXT,
        category TEXT,
        copies INTEGER,
        language TEXT,
        publisher TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        book_id INTEGER,
        status TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cart (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        book_id INTEGER
    )
    """)

    cursor.execute("""
    INSERT OR IGNORE INTO users (id,username,password,role)
    VALUES (1,'admin','1234','admin')
    """)

    cursor.execute("""
    INSERT OR IGNORE INTO users (id,username,password,role)
    VALUES (2,'user','1234','user')
    """)

    conn.commit()
    conn.close()


# HOME
@app.route("/")
def home():
    return render_template("index.html")


# LOGIN
@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username,password)
        ).fetchone()

        conn.close()

        if user:

            session["user_id"] = user["id"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect("/dashboard")

            else:
                return redirect("/user-dashboard")

        return "Invalid Login"

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ================= ADMIN =================

@app.route("/dashboard")
def dashboard():

    if session.get("role") != "admin":
        return redirect("/login")

    conn = get_db_connection()
    total_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    conn.close()

    return render_template("dashboard.html", total_books=total_books)


@app.route("/add-book", methods=["GET","POST"])
def add_book():

    if session.get("role") != "admin":
        return redirect("/login")

    if request.method == "POST":

        barcode = request.form["barcode"]
        title = request.form["title"]
        author = request.form["author"]
        category = request.form["category"]
        copies = int(request.form["copies"])
        language = request.form["language"]
        publisher = request.form["publisher"]

        conn = get_db_connection()

        book = conn.execute(
            "SELECT * FROM books WHERE barcode=?",
            (barcode,)
        ).fetchone()

        if book:

            conn.execute(
                "UPDATE books SET copies = copies + ? WHERE barcode=?",
                (copies,barcode)
            )

        else:

            conn.execute("""
            INSERT INTO books
            (barcode,title,author,category,copies,language,publisher)
            VALUES (?,?,?,?,?,?,?)
            """,(barcode,title,author,category,copies,language,publisher))

        conn.commit()
        conn.close()

        return redirect("/books")

    return render_template("add_book.html")


@app.route("/books")
def books():

    if session.get("role") != "admin":
        return redirect("/login")

    conn = get_db_connection()
    books = conn.execute("SELECT * FROM books").fetchall()
    conn.close()

    return render_template("books.html", books=books)


@app.route("/delete/<int:id>")
def delete(id):

    if session.get("role") != "admin":
        return redirect("/login")

    conn = get_db_connection()
    conn.execute("DELETE FROM books WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/books")


@app.route("/edit/<int:id>", methods=["GET","POST"])
def edit_book(id):

    if session.get("role") != "admin":
        return redirect("/login")

    conn = get_db_connection()

    if request.method == "POST":

        copies = request.form["copies"]

        conn.execute(
            "UPDATE books SET copies=? WHERE id=?",
            (copies,id)
        )

        conn.commit()
        conn.close()

        return redirect("/books")

    book = conn.execute(
        "SELECT * FROM books WHERE id=?",
        (id,)
    ).fetchone()

    conn.close()

    return render_template("edit.html", book=book)


# ADMIN VIEW REQUESTS
@app.route("/admin-requests")
def admin_requests():

    if session.get("role") != "admin":
        return redirect("/login")

    conn = get_db_connection()

    requests = conn.execute("""
    SELECT requests.id,
           users.username,
           books.title,
           requests.status,
           books.id as book_id
    FROM requests
    JOIN users ON users.id = requests.user_id
    JOIN books ON books.id = requests.book_id
    """).fetchall()

    conn.close()

    return render_template("requests.html", requests=requests)


@app.route("/approve-request/<int:request_id>")
def approve_request(request_id):

    if session.get("role") != "admin":
        return redirect("/login")

    conn = get_db_connection()

    req = conn.execute(
        "SELECT book_id FROM requests WHERE id=?",
        (request_id,)
    ).fetchone()

    conn.execute(
        "UPDATE books SET copies = copies - 1 WHERE id=?",
        (req["book_id"],)
    )

    conn.execute(
        "UPDATE requests SET status='approved' WHERE id=?",
        (request_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/admin-requests")


# ================= USER =================

@app.route("/user-dashboard")
def user_dashboard():

    if session.get("role") != "user":
        return redirect("/login")

    return render_template("user/user_dashboard.html")


@app.route("/user-books")
def user_books():

    if session.get("role") != "user":
        return redirect("/login")

    conn = get_db_connection()
    books = conn.execute("SELECT * FROM books").fetchall()
    conn.close()

    return render_template("user/view_book.html", books=books)



@app.route("/add-to-cart/<int:book_id>")
def add_to_cart(book_id):

    if session.get("role") != "user":
        return redirect("/login")

    user_id = session["user_id"]

    conn = get_db_connection()

    conn.execute(
        "INSERT INTO cart (user_id,book_id) VALUES (?,?)",
        (user_id,book_id)
    )

    conn.commit()
    conn.close()

    return redirect("/cart")



@app.route("/cart")
def cart():

    if session.get("role") != "user":
        return redirect("/login")

    user_id = session["user_id"]

    conn = get_db_connection()

    cart_items = conn.execute("""
    SELECT books.id,
           books.title,
           books.author,
           books.category
    FROM cart
    JOIN books ON books.id = cart.book_id
    WHERE cart.user_id = ?
    """,(user_id,)).fetchall()

    conn.close()

    return render_template("user/carts.html", cart_items=cart_items)


@app.route("/remove-from-cart/<int:book_id>")
def remove_from_cart(book_id):

    user_id = session["user_id"]

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM cart WHERE user_id=? AND book_id=?",
        (user_id, book_id)
    )

    conn.commit()
    conn.close()

    return redirect("/cart")


@app.route("/request-book/<int:book_id>")
def request_book(book_id):

    user_id = session["user_id"]

    conn = get_db_connection()

    conn.execute(
        "INSERT INTO requests (user_id,book_id,status) VALUES (?,?,?)",
        (user_id,book_id,"pending")
    )

    conn.commit()
    conn.close()

    return redirect("/cart")


if __name__ == "__main__":
    create_table()
    app.run(debug=True)
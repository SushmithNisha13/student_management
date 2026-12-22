import os
import sqlite3
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, flash, g

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-for-production")

# On Render, set DB_PATH to a mounted persistent disk path (for example /var/data/students.db).
# Locally, the database is created in the project folder.
DATABASE = os.environ.get("DB_PATH", str(Path(__file__).with_name("students.db")))

def get_db():
    if "db" not in g:
        Path(DATABASE).parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                register_no TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                email TEXT NOT NULL,
                year INTEGER NOT NULL CHECK(year BETWEEN 1 AND 5)
            )
        """)
        g.db.commit()
    return g.db

@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

@app.route("/", methods=["GET"])
def index():
    students = get_db().execute(
        "SELECT * FROM students ORDER BY register_no"
    ).fetchall()
    return render_template("index.html", students=students)

@app.route("/add", methods=["GET", "POST"])
def add_student():
    if request.method == "POST":
        register_no = request.form.get("register_no", "").strip().upper()
        name = request.form.get("name", "").strip()
        department = request.form.get("department", "").strip()
        email = request.form.get("email", "").strip()
        year_raw = request.form.get("year", "").strip()

        if not all([register_no, name, department, email, year_raw]):
            flash("Please fill in all fields.", "error")
            return render_template("add_student.html")

        try:
            year = int(year_raw)
            if year < 1 or year > 5:
                raise ValueError
        except ValueError:
            flash("Year must be a number between 1 and 5.", "error")
            return render_template("add_student.html")

        if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            flash("Enter a valid email address.", "error")
            return render_template("add_student.html")

        try:
            db = get_db()
            db.execute(
                "INSERT INTO students (register_no, name, department, email, year) VALUES (?, ?, ?, ?, ?)",
                (register_no, name, department, email, year)
            )
            db.commit()
            flash("Student added successfully.", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("A student with this register number already exists.", "error")

    return render_template("add_student.html")

@app.route("/search", methods=["GET"])
def search_student():
    register_no = request.args.get("register_no", "").strip().upper()
    student = None
    searched = bool(register_no)
    if searched:
        student = get_db().execute(
            "SELECT * FROM students WHERE register_no = ?", (register_no,)
        ).fetchone()
    return render_template("search.html", student=student,
                           register_no=register_no, searched=searched)

@app.route("/delete/<register_no>", methods=["POST"])
def delete_student(register_no):
    db = get_db()
    cursor = db.execute(
        "DELETE FROM students WHERE register_no = ?", (register_no.upper(),)
    )
    db.commit()
    if cursor.rowcount:
        flash("Student record deleted.", "success")
    else:
        flash("Student record was not found.", "error")
    return redirect(url_for("index"))

@app.route("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)

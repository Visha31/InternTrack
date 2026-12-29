import sqlite3
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

database = Path(app.instance_path) / "interntrack.db"
database.parent.mkdir(parents=True, exist_ok=True)


def connect_db():
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    return connection


with connect_db() as connection:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS internships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            domain TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/login")
def login():
    return render_template("login.html")


@app.route("/register")
def register():
    return render_template("register.html")


@app.route("/dashboard")
def dashboard():
    with connect_db() as connection:
        internships = connection.execute(
            "SELECT COUNT(*) FROM internships"
        ).fetchone()[0]

        total_attendance = connection.execute(
            "SELECT COUNT(*) FROM attendance"
        ).fetchone()[0]

        present = connection.execute(
            "SELECT COUNT(*) FROM attendance WHERE status = 'Present'"
        ).fetchone()[0]

        completed = connection.execute(
            "SELECT COUNT(*) FROM tasks WHERE status = 'Completed'"
        ).fetchone()[0]

        interviews = connection.execute(
            "SELECT COUNT(*) FROM interviews"
        ).fetchone()[0]

        selected = connection.execute(
            "SELECT COUNT(*) FROM interviews WHERE result = 'Selected'"
        ).fetchone()[0]

    percentage = round(present / total_attendance * 100, 1) if total_attendance else 0

    return render_template(
        "dashboard.html",
        internships=internships,
        percentage=percentage,
        completed=completed,
        interviews=interviews,
        selected=selected
    )


@app.route("/internship", methods=["GET", "POST"])
def internship():
    with connect_db() as connection:
        if request.method == "POST":
            company = request.form["company"].strip()
            domain = request.form["domain"].strip()
            start = request.form["start"]
            end = request.form["end"]
            status = request.form["status"]

            if not company or not domain or end < start:
                return "Enter valid details and dates.", 400

            connection.execute(
                """INSERT INTO internships
                (company, domain, start_date, end_date, status)
                VALUES (?, ?, ?, ?, ?)""",
                (company, domain, start, end, status)
            )

            return redirect(url_for("internship"))

        records = connection.execute(
            "SELECT * FROM internships ORDER BY id DESC"
        ).fetchall()

    return render_template("internship.html", records=records)


with connect_db() as connection:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            internship_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            assigned TEXT NOT NULL,
            due TEXT NOT NULL,
            status TEXT NOT NULL,
            skills TEXT
        )
    """)


@app.route("/tasks", methods=["GET", "POST"])
def tasks():
    with connect_db() as connection:
        if request.method == "POST":
            connection.execute("""
                INSERT INTO tasks
                (internship_id, name, description, assigned,
                 due, status, skills)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                request.form["internship_id"],
                request.form["name"],
                request.form["description"],
                request.form["assigned"],
                request.form["due"],
                request.form["status"],
                request.form["skills"]
            ))

            return redirect(url_for("tasks"))

        internships = connection.execute(
            "SELECT * FROM internships"
        ).fetchall()

        records = connection.execute("""
            SELECT tasks.*, internships.company
            FROM tasks
            JOIN internships ON internships.id = tasks.internship_id
            ORDER BY tasks.id DESC
        """).fetchall()

    return render_template(
        "tasks.html",
        internships=internships,
        records=records
    )

with connect_db() as connection:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            date TEXT NOT NULL,
            type TEXT NOT NULL,
            result TEXT NOT NULL,
            notes TEXT
        )
    """)


@app.route("/interviews", methods=["GET", "POST"])
def interviews():
    with connect_db() as connection:
        if request.method == "POST":
            connection.execute("""
                INSERT INTO interviews
                (company, role, date, type, result, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                request.form["company"],
                request.form["role"],
                request.form["date"],
                request.form["type"],
                request.form["result"],
                request.form.get("notes", "")
            ))

            return redirect(url_for("interviews"))

        records = connection.execute(
            "SELECT * FROM interviews ORDER BY date DESC"
        ).fetchall()

    return render_template("interviews.html", records=records)


with connect_db() as connection:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            internship_id INTEGER NOT NULL,
            day TEXT NOT NULL,
            status TEXT NOT NULL,
            notes TEXT,
            UNIQUE(internship_id, day)
        )
    """)


@app.route("/attendance", methods=["GET", "POST"])
def attendance():
    with connect_db() as connection:
        if request.method == "POST":
            internship_id = request.form["internship_id"]
            day = request.form["day"]
            status = request.form["status"]
            notes = request.form.get("notes", "")

            connection.execute("""
                INSERT INTO attendance
                (internship_id, day, status, notes)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(internship_id, day)
                DO UPDATE SET status = excluded.status,
                              notes = excluded.notes
            """, (internship_id, day, status, notes))

            return redirect(url_for("attendance"))

        internships = connection.execute(
            "SELECT * FROM internships ORDER BY company"
        ).fetchall()

        records = connection.execute("""
            SELECT attendance.*, internships.company
            FROM attendance
            JOIN internships ON internships.id = attendance.internship_id
            ORDER BY attendance.day DESC
        """).fetchall()

    return render_template(
        "attendance.html",
        internships=internships,
        records=records
    )

if __name__ == "__main__":
    app.run(port=5002)
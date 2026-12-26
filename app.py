from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from difflib import SequenceMatcher
from pathlib import Path

app = Flask(__name__)
app.secret_key = "ecobridge-demo-key"
DB = Path(__file__).with_name("ecobridge.db")

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def setup():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            location TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            location TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            urgency TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")

def match_score(donation, req):
    category = 45 if donation["category"].lower() == req["category"].lower() else 0
    location = 35 if donation["location"].strip().lower() == req["location"].strip().lower() else 0
    name = int(20 * SequenceMatcher(None, donation["item_name"].lower(), req["item_name"].lower()).ratio())
    return category + location + name

@app.route("/")
def home():
    with connect() as con:
        donations = con.execute("SELECT * FROM items ORDER BY id DESC LIMIT 8").fetchall()
        requests = con.execute("SELECT * FROM requests ORDER BY id DESC LIMIT 8").fetchall()
        donation_count = con.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        request_count = con.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
        matches = []
        for req in requests:
            candidates = con.execute("SELECT * FROM items WHERE lower(category)=lower(?)", (req["category"],)).fetchall()
            ranked = sorted([(match_score(item, req), item) for item in candidates], key=lambda x: x[0], reverse=True)
            if ranked and ranked[0][0] >= 45:
                matches.append({"request": req, "item": ranked[0][1], "score": ranked[0][0]})
    return render_template("index.html", donations=donations, requests=requests,
                           donation_count=donation_count, request_count=request_count, matches=matches)

@app.route("/donate", methods=["POST"])
def donate():
    data = (request.form.get("item_name","").strip(), request.form.get("category",""),
            request.form.get("location","").strip(), request.form.get("quantity","1"),
            request.form.get("description","").strip())
    if not data[0] or not data[2] or not data[3].isdigit() or int(data[3]) < 1:
        flash("Please enter a valid item, location and quantity.")
    else:
        with connect() as con:
            con.execute("INSERT INTO items(item_name,category,location,quantity,description) VALUES(?,?,?,?,?)", data)
        flash("Donation added successfully!")
    return redirect(url_for("home"))

@app.route("/request", methods=["POST"])
def make_request():
    data = (request.form.get("item_name","").strip(), request.form.get("category",""),
            request.form.get("location","").strip(), request.form.get("quantity","1"),
            request.form.get("urgency","Normal"))
    if not data[0] or not data[2] or not data[3].isdigit() or int(data[3]) < 1:
        flash("Please enter a valid request.")
    else:
        with connect() as con:
            con.execute("INSERT INTO requests(item_name,category,location,quantity,urgency) VALUES(?,?,?,?,?)", data)
        flash("Request submitted successfully!")
    return redirect(url_for("home"))

@app.route("/clear-demo", methods=["POST"])
def clear_demo():
    with connect() as con:
        con.execute("DELETE FROM items")
        con.execute("DELETE FROM requests")
    flash("Demo records cleared.")
    return redirect(url_for("home"))

setup()
if __name__ == "__main__":
    app.run(debug=True)

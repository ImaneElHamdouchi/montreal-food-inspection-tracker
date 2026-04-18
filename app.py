import re
import sqlite3
from flask import Flask, jsonify, render_template, request, send_file
from apscheduler.schedulers.background import BackgroundScheduler
from import_data import main as sync_data
# from datetime import datetime, timedelta

app = Flask(__name__)
DB_PATH = "db/violations.db"

scheduler = BackgroundScheduler()
scheduler.add_job(sync_data, "cron", hour=0, minute=0)
# run_time = datetime.now() + timedelta(seconds=10)
# scheduler.add_job(sync_data, "date", run_date=run_time)
scheduler.start()


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/recherche")
def recherche():
    etablissement = request.args.get("etablissement", "").strip()
    proprietaire = request.args.get("proprietaire", "").strip()
    rue = request.args.get("rue", "").strip()

    conditions = []
    params = []

    if etablissement:
        conditions.append("etablissement LIKE ?")
        params.append(f"%{etablissement}%")
    if proprietaire:
        conditions.append("proprietaire LIKE ?")
        params.append(f"%{proprietaire}%")
    if rue:
        conditions.append("adresse LIKE ?")
        params.append(f"%{rue}%")

    violations = []
    if conditions:
        sql = "SELECT * FROM violations WHERE " + " OR ".join(conditions)
        conn = get_db_connection()
        try:
            violations = conn.execute(sql, params).fetchall()
        finally:
            conn.close()

    return render_template(
        "results.html",
        violations=violations,
        etablissement=etablissement,
        proprietaire=proprietaire,
        rue=rue,
    )


DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@app.route("/contrevenants")
def contrevenants():
    du = request.args.get("du", "").strip()
    au = request.args.get("au", "").strip()

    if not du or not au or not DATE_RE.match(du) or not DATE_RE.match(au):
        return jsonify(
            {"error": "Paramètres 'du' et 'au' requis (format YYYY-MM-DD)."}
        ), 400

    du_db = du.replace("-", "")
    au_db = au.replace("-", "")

    sql = "SELECT * FROM violations WHERE date BETWEEN ? AND ?"
    conn = get_db_connection()
    try:
        rows = conn.execute(sql, (du_db, au_db)).fetchall()
    finally:
        conn.close()

    return jsonify([dict(row) for row in rows])


@app.route("/restaurants")
def restaurants():
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT DISTINCT etablissement FROM violations"
            " WHERE etablissement IS NOT NULL AND etablissement != ''"
            " ORDER BY etablissement"
        ).fetchall()
    finally:
        conn.close()
    return jsonify([row["etablissement"] for row in rows])


@app.route("/infractions")
def infractions():
    etablissement = request.args.get("etablissement", "").strip()
    if not etablissement:
        return jsonify(
            {"error": "Paramètre 'etablissement' requis."}
        ), 400

    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM violations WHERE etablissement = ?",
            (etablissement,)
        ).fetchall()
    finally:
        conn.close()
    return jsonify([dict(row) for row in rows])


@app.route("/doc")
def doc():
    return send_file("static/doc.html")


if __name__ == "__main__":
    app.run(debug=True)

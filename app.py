import sqlite3
from flask import Flask, render_template, request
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


if __name__ == "__main__":
    app.run(debug=True)

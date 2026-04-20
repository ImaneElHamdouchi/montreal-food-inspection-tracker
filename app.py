import base64
import csv
import io
import re
import sqlite3
import xml.etree.ElementTree as ET
from datetime import datetime
from flask import Flask, Response, jsonify, render_template, request, send_file
from werkzeug.security import check_password_hash
from apscheduler.schedulers.background import BackgroundScheduler
from import_data import main as sync_data
import jsonschema
# from datetime import datetime, timedelta

app = Flask(__name__)
DB_PATH = "db/violations.db"
CONTREVENANT_UPDATE_FIELDS = (
    "etablissement",
    "proprietaire",
    "adresse",
    "ville",
)

scheduler = BackgroundScheduler()
scheduler.add_job(sync_data, "cron", hour=0, minute=0)
# run_time = datetime.now() + timedelta(seconds=10)
# scheduler.add_job(sync_data, "date", run_date=run_time)
scheduler.start()


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def valider_authentification_basic(requete):
    """Valide les credentials Basic Auth d'une requête entrante."""
    entete_auth = requete.headers.get("Authorization", "")
    if not entete_auth.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(entete_auth[6:]).decode("utf-8")
        nom_utilisateur, mot_de_passe = decoded.split(":", 1)
    except Exception:
        return False
    conn = get_db_connection()
    try:
        utilisateur = conn.execute(
            "SELECT mot_de_passe FROM utilisateurs"
            " WHERE nom_utilisateur = ?",
            (nom_utilisateur,),
        ).fetchone()
    finally:
        conn.close()
    if utilisateur is None:
        return False
    return check_password_hash(utilisateur["mot_de_passe"], mot_de_passe)


def get_contrevenant_actuel(conn, business_id):
    return conn.execute(
        """
        SELECT business_id, etablissement, proprietaire, adresse, ville
        FROM violations
        WHERE business_id = ?
        LIMIT 1
        """,
        (business_id,),
    ).fetchone()


def valider_payload_contrevenant(data):
    if data is None:
        return "Corps JSON invalide ou manquant."

    if not isinstance(data, dict):
        return "Le corps JSON doit être un objet."

    invalid_fields = [
        key for key in data
        if key not in CONTREVENANT_UPDATE_FIELDS
    ]
    if invalid_fields:
        return "Les champs fournis sont invalides."

    if not data:
        return "Au moins un champ doit être fourni."

    for key, value in data.items():
        if not isinstance(value, str) or not value.strip():
            return (
                "Chaque champ fourni doit être une chaine non vide."
            )

    return None


def construire_update_contrevenant(snapshot, data):
    merged = {}
    for field in CONTREVENANT_UPDATE_FIELDS:
        merged[field] = data.get(field, snapshot[field]).strip()
    return merged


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


@app.route("/contrevenant/<int:business_id>", methods=["DELETE"])
def supprimer_contrevenant(business_id):
    if not valider_authentification_basic(request):
        return (
            jsonify({"error": "Authentification requise."}),
            401,
            {"WWW-Authenticate": 'Basic realm="Contrevenants"'},
        )
    conn = get_db_connection()
    try:
        contrevenant = get_contrevenant_actuel(conn, business_id)
        if contrevenant is None:
            return jsonify({"error": "Contrevenant introuvable."}), 404

        conn.execute(
            """
            INSERT INTO contrevenants_manuel (
                business_id, supprime, etablissement,
                proprietaire, adresse, ville
            ) VALUES (?, 1, NULL, NULL, NULL, NULL)
            ON CONFLICT(business_id) DO UPDATE SET
                supprime = excluded.supprime,
                etablissement = excluded.etablissement,
                proprietaire = excluded.proprietaire,
                adresse = excluded.adresse,
                ville = excluded.ville
            """,
            (business_id,),
        )
        conn.execute(
            "DELETE FROM violations WHERE business_id = ?",
            (business_id,),
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify(
        {"message": "Contrevenant supprimé avec succès."}
    ), 200


@app.route("/contrevenant/<int:business_id>", methods=["PUT"])
def modifier_contrevenant(business_id):
    if not valider_authentification_basic(request):
        return (
            jsonify({"error": "Authentification requise."}),
            401,
            {"WWW-Authenticate": 'Basic realm="Contrevenants"'},
        )
    data = request.get_json(silent=True)
    error_message = valider_payload_contrevenant(data)
    if error_message:
        return jsonify({"error": error_message}), 400

    conn = get_db_connection()
    try:
        contrevenant = get_contrevenant_actuel(conn, business_id)
        if contrevenant is None:
            return jsonify({"error": "Contrevenant introuvable."}), 404

        updated_values = construire_update_contrevenant(contrevenant, data)

        conn.execute(
            """
            UPDATE violations
            SET etablissement = ?,
                proprietaire = ?,
                adresse = ?,
                ville = ?
            WHERE business_id = ?
            """,
            (
                updated_values["etablissement"],
                updated_values["proprietaire"],
                updated_values["adresse"],
                updated_values["ville"],
                business_id,
            ),
        )
        conn.execute(
            """
            INSERT INTO contrevenants_manuel (
                business_id, supprime, etablissement,
                proprietaire, adresse, ville
            ) VALUES (?, 0, ?, ?, ?, ?)
            ON CONFLICT(business_id) DO UPDATE SET
                supprime = excluded.supprime,
                etablissement = excluded.etablissement,
                proprietaire = excluded.proprietaire,
                adresse = excluded.adresse,
                ville = excluded.ville
            """,
            (
                business_id,
                updated_values["etablissement"],
                updated_values["proprietaire"],
                updated_values["adresse"],
                updated_values["ville"],
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify(
        {
            "message": "Contrevenant modifié avec succès.",
            "contrevenant": {
                "business_id": business_id,
                **updated_values,
            },
        }
    ), 200


@app.route("/etablissements")
def etablissements():
    """Retourne la liste des établissements avec leur nombre d'infractions."""
    conn = get_db_connection()
    try:
        lignes = conn.execute(
            """
            SELECT etablissement, COUNT(*) AS nb_infractions
            FROM violations
            WHERE etablissement IS NOT NULL AND etablissement != ''
            GROUP BY etablissement
            ORDER BY nb_infractions DESC
            """
        ).fetchall()
    finally:
        conn.close()
    return jsonify([dict(ligne) for ligne in lignes])


@app.route("/etablissements.xml")
def etablissements_xml():
    """Retourne les établissements avec leur nombre d'infractions en XML."""
    conn = get_db_connection()
    try:
        lignes = conn.execute(
            """
            SELECT etablissement, COUNT(*) AS nb_infractions
            FROM violations
            WHERE etablissement IS NOT NULL AND etablissement != ''
            GROUP BY etablissement
            ORDER BY nb_infractions DESC
            """
        ).fetchall()
    finally:
        conn.close()

    racine = ET.Element("etablissements")
    for ligne in lignes:
        noeud = ET.SubElement(racine, "etablissement")
        ET.SubElement(noeud, "nom").text = ligne["etablissement"]
        ET.SubElement(noeud, "nb_infractions").text = str(
            ligne["nb_infractions"]
        )

    contenu = ET.tostring(racine, encoding="unicode", xml_declaration=False)
    contenu_utf8 = '<?xml version="1.0" encoding="UTF-8"?>\n' + contenu
    return Response(contenu_utf8, mimetype="application/xml; charset=utf-8")


@app.route("/etablissements.csv")
def etablissements_csv():
    """Retourne les établissements avec leur nombre d'infractions en CSV."""
    conn = get_db_connection()
    try:
        lignes = conn.execute(
            """
            SELECT etablissement, COUNT(*) AS nb_infractions
            FROM violations
            WHERE etablissement IS NOT NULL AND etablissement != ''
            GROUP BY etablissement
            ORDER BY nb_infractions DESC
            """
        ).fetchall()
    finally:
        conn.close()

    sortie = io.StringIO()
    ecrivain = csv.writer(sortie)
    ecrivain.writerow(["etablissement", "nb_infractions"])
    for ligne in lignes:
        ecrivain.writerow([ligne["etablissement"], ligne["nb_infractions"]])

    contenu = sortie.getvalue().encode("utf-8")
    return Response(
        contenu,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": "attachment; filename=etablissements.csv"
        },
    )


@app.route("/doc")
def doc():
    return send_file("static/doc.html")


INSPECTION_SCHEMA = {
    "type": "object",
    "properties": {
        "etablissement": {"type": "string", "minLength": 1},
        "adresse": {"type": "string", "minLength": 1},
        "ville": {"type": "string", "minLength": 1},
        "date_visite": {
            "type": "string",
            "pattern": r"^\d{4}-\d{2}-\d{2}$"
        },
        "nom_client": {"type": "string", "minLength": 1},
        "prenom_client": {"type": "string", "minLength": 1},
        "description": {"type": "string", "minLength": 1},
    },
    "required": [
        "etablissement", "adresse", "ville", "date_visite",
        "nom_client", "prenom_client", "description"
    ],
    "additionalProperties": False
}


@app.route("/inspection", methods=["POST"])
def inspection():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Corps JSON invalide ou manquant."}), 400

    validator = jsonschema.Draft7Validator(INSPECTION_SCHEMA)
    errors = sorted(validator.iter_errors(data), key=str)
    if errors:
        messages = [e.message for e in errors]
        return jsonify(
            {"error": "Données invalides.", "details": messages}
        ), 400

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO inspections"
            " (etablissement, adresse, ville, date_visite,"
            "  prenom_client, nom_client, description, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                data["etablissement"],
                data["adresse"],
                data["ville"],
                data["date_visite"],
                data["prenom_client"],
                data["nom_client"],
                data["description"],
                now,
            )
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify({"message": "Demande d'inspection créée avec succès."}), 201


@app.route("/inspection/<int:id>", methods=["DELETE"])
def supprimer_inspection(id):
    """Supprime une demande d'inspection selon son identifiant."""
    conn = get_db_connection()
    try:
        # Vérifier que la demande existe avant de la supprimer
        inspection = conn.execute(
            "SELECT id FROM inspections WHERE id = ?", (id,)
        ).fetchone()

        if inspection is None:
            return jsonify(
                {"error": "Demande d'inspection introuvable."}
            ), 404

        conn.execute("DELETE FROM inspections WHERE id = ?", (id,))
        conn.commit()
    finally:
        conn.close()

    return jsonify(
        {"message": "Demande d'inspection supprimée avec succès."}
    ), 200


@app.route("/plainte")
def plainte():
    return render_template("plainte.html")


if __name__ == "__main__":
    app.run(debug=True)

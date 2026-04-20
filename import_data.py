import csv
import io
import smtplib
import sqlite3
import urllib.request
from email.message import EmailMessage

import yaml

CSV_URL = (
    "https://data.montreal.ca/dataset/05a9e718-6810-4e73-8bb9-5955efeb91a0"
    "/resource/7f939a08-be8a-45e1-b208-d8744dca8fc6/download/violations.csv"
)
DB_PATH = "db/violations.db"
CONFIG_PATH = "config.yaml"


def charger_config():
    """Charge la configuration depuis le fichier YAML."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def obtenir_ids_existants(conn):
    """Retourne l'ensemble des id_poursuite présents dans la base."""
    rows = conn.execute(
        "SELECT id_poursuite FROM violations"
    ).fetchall()
    return {row["id_poursuite"] for row in rows}


def fetch_csv(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as response:
        return response.read().decode("utf-8")


def insert_violations(conn, rows):
    sql = """
        INSERT OR REPLACE INTO violations (
            id_poursuite, business_id, date, description, adresse,
            date_jugement, etablissement, montant, proprietaire,
            ville, statut, date_statut, categorie
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    for row in rows:
        conn.execute(sql, (
            int(row["id_poursuite"]),
            int(row["business_id"]),
            row["date"],
            row["description"],
            row["adresse"],
            row["date_jugement"],
            row["etablissement"],
            int(row["montant"]) if row["montant"] else None,
            row["proprietaire"],
            row["ville"],
            row["statut"],
            row["date_statut"],
            row["categorie"],
        ))


def obtenir_nouvelles_violations(conn, ids_avant):
    """Retourne les violations ajoutées lors de la dernière importation."""
    rows = conn.execute("SELECT * FROM violations").fetchall()
    return [
        dict(row) for row in rows
        if row["id_poursuite"] not in ids_avant
    ]


def deduplicer_par_etablissement(violations):
    """Élimine les doublons en gardant un enregistrement par établissement."""
    vus = set()
    resultat = []
    for v in violations:
        nom = v.get("etablissement") or ""
        if nom not in vus:
            vus.add(nom)
            resultat.append(v)
    return resultat


def construire_corps_courriel(violations):
    """Construit le corps texte du courriel de nouvelles violations."""
    lignes = [
        "Nouvelles contraventions détectées lors de la dernière"
        " importation :",
        "",
    ]
    for v in violations:
        etablissement = v.get("etablissement") or "Inconnu"
        adresse = v.get("adresse") or ""
        ville = v.get("ville") or ""
        lignes.append(f"- {etablissement} ({adresse}, {ville})")
    return "\n".join(lignes)


def envoyer_courriel_nouvelles_violations(violations, config):
    """Envoie un courriel listant les nouvelles violations sans doublon."""
    cfg = config.get("courriel", {})
    destinataire = cfg.get("destinataire")
    if not destinataire:
        print("Aucun destinataire configuré, courriel non envoyé.")
        return

    expediteur = cfg.get("expediteur") or destinataire
    sujet = cfg.get(
        "sujet", "Nouvelles contraventions alimentaires détectées"
    )
    corps = construire_corps_courriel(violations)

    msg = EmailMessage()
    msg["From"] = expediteur
    msg["To"] = destinataire
    msg["Subject"] = sujet
    msg.set_content(corps)

    serveur = cfg.get("smtp_serveur", "localhost")
    port = cfg.get("smtp_port", 25)
    utilisateur = cfg.get("smtp_utilisateur") or None
    mot_de_passe = cfg.get("smtp_mot_de_passe") or None

    with smtplib.SMTP(serveur, port) as smtp:
        if cfg.get("tls", False):
            smtp.starttls()
        if utilisateur and mot_de_passe:
            smtp.login(utilisateur, mot_de_passe)
        smtp.sendmail(expediteur, destinataire, msg.as_string())
    print(f"Courriel envoyé à {destinataire}.")


def apply_manual_changes(conn):
    # On retire les contrevenants supprimés après l'import quotidien.
    conn.execute(
        """
        DELETE FROM violations
        WHERE business_id IN (
            SELECT business_id
            FROM contrevenants_manuel
            WHERE supprime = 1
        )
        """
    )

    # On réapplique ensuite les modifications manuelles conservées.
    rows = conn.execute(
        """
        SELECT business_id, etablissement, proprietaire, adresse, ville
        FROM contrevenants_manuel
        WHERE supprime = 0
        """
    ).fetchall()

    for row in rows:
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
                row["etablissement"],
                row["proprietaire"],
                row["adresse"],
                row["ville"],
                row["business_id"],
            ),
        )


def main():
    print("Téléchargement des données...")
    csv_data = fetch_csv(CSV_URL)

    reader = csv.DictReader(io.StringIO(csv_data))
    rows = list(reader)
    print(f"{len(rows)} contraventions récupérées.")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        ids_avant = obtenir_ids_existants(conn)
        insert_violations(conn, rows)
        apply_manual_changes(conn)
        conn.commit()
        print("Données insérées avec succès.")

        nouvelles = obtenir_nouvelles_violations(conn, ids_avant)
        if nouvelles:
            sans_doublons = deduplicer_par_etablissement(nouvelles)
            print(
                f"{len(sans_doublons)} nouveaux établissements avec"
                " contraventions détectés."
            )
            try:
                config = charger_config()
                envoyer_courriel_nouvelles_violations(
                    sans_doublons, config
                )
            except Exception as e:
                print(f"Erreur lors de l'envoi du courriel : {e}")
        else:
            print("Aucune nouvelle contravention détectée.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

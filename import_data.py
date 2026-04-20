import csv
import io
import sqlite3
import urllib.request

CSV_URL = (
    "https://data.montreal.ca/dataset/05a9e718-6810-4e73-8bb9-5955efeb91a0"
    "/resource/7f939a08-be8a-45e1-b208-d8744dca8fc6/download/violations.csv"
)
DB_PATH = "db/violations.db"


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
        insert_violations(conn, rows)
        apply_manual_changes(conn)
        conn.commit()
        print("Données insérées avec succès.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

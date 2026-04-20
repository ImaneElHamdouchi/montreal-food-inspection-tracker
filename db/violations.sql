CREATE TABLE IF NOT EXISTS violations (
    id_poursuite INTEGER PRIMARY KEY,
    business_id INTEGER,
    date TEXT,
    description TEXT,
    adresse TEXT,
    date_jugement TEXT,
    etablissement TEXT,
    montant INTEGER,
    proprietaire TEXT,
    ville TEXT,
    statut TEXT,
    date_statut TEXT,
    categorie TEXT
);

CREATE TABLE IF NOT EXISTS inspections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    etablissement TEXT NOT NULL,
    adresse TEXT NOT NULL,
    ville TEXT NOT NULL,
    date_visite TEXT NOT NULL,
    prenom_client TEXT NOT NULL,
    nom_client TEXT NOT NULL,
    description TEXT NOT NULL,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS contrevenants_manuel (
    business_id INTEGER PRIMARY KEY,
    supprime INTEGER NOT NULL DEFAULT 0,
    etablissement TEXT,
    proprietaire TEXT,
    adresse TEXT,
    ville TEXT
);

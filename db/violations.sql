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

CREATE TABLE IF NOT EXISTS utilisateurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom_utilisateur TEXT NOT NULL UNIQUE,
    mot_de_passe TEXT NOT NULL
);

INSERT OR IGNORE INTO utilisateurs (nom_utilisateur, mot_de_passe)
VALUES (
    'admin',
    'scrypt:32768:8:1$Wac9wTv7NcdhN8De$0f4a87e153b4f1cb984d7bc8a85a7eb1c5e2d4683fe441256e9aabff43f9964e6fe0a37399c51a2d1b256175dddf64da59688eda734a0ecec3de85cea4658ea1'
);

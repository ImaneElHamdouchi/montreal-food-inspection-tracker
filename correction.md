# Correction

## A1

### Comment tester

1. S'assurer que la base de données existe (elle est fournie vide dans `db/`) :

```bash
# Recréer la base de données si nécessaire
python3 -c "
import sqlite3
conn = sqlite3.connect('db/violations.db')
with open('db/violations.sql') as f:
    conn.executescript(f.read())
conn.commit(); conn.close()
"
```

2. Lancer le script d'importation depuis la racine du projet :

```bash
python3 import_data.py
```

Le script affiche le nombre de contraventions récupérées et confirme
l'insertion.

3. Vérifier les données insérées :

```bash
python3 -c "
import sqlite3
conn = sqlite3.connect('db/violations.db')
count = conn.execute('SELECT COUNT(*) FROM violations').fetchone()[0]
print(f'{count} lignes dans la table violations')
conn.close()
"
```

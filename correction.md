# Correction

# TODO!!! VIDER LA DB AVANT DE ZIP ET ENVOYER

# TODO!!! RENOMMER violations.sql to db.sql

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

## A2

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Installer les dépendances si ce n'est pas déjà fait :

```bash
pip install -r requirements.txt
```

3. Lancer l'application :

```bash
python3 app.py
```

4. Ouvrir le navigateur à l'adresse `http://127.0.0.1:5000/`.

5. Effectuer une recherche, par exemple :
   - **Nom d'établissement** : `pizza`
   - **Propriétaire** : `tremblay`
   - **Rue** : `rosemont`

   Les résultats s'affichent sur la page `/recherche` avec l'ensemble des champs de chaque contravention trouvée.

## A3

### Comment tester

1. Installer les dépendances :

```bash
pip install -r requirements.txt
```

2. Lancer l'application :

```bash
python3 app.py
```

3. Vérifier que le scheduler et l'application démarrent sans erreur dans les logs de démarrage Flask.

4. Pour tester le déclenchement sans attendre minuit, modifier temporairement le job dans `app.py` pour qu'il s'exécute dans quelques secondes :

```python
from datetime import datetime, timedelta
run_time = datetime.now() + timedelta(seconds=10)
scheduler.add_job(sync_data, "date", run_date=run_time)
```

Relancer l'application et observer après ~10 secondes les messages de téléchargement et d'insertion dans la console.

## A4

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Lancer l'application :

```bash
python3 app.py
```

3. Tester le service REST :

```bash
# Requête valide – retourne du JSON
curl "http://127.0.0.1:5000/contrevenants?du=2012-01-01&au=2013-12-31"

# Paramètres manquants – retourne HTTP 400
curl "http://127.0.0.1:5000/contrevenants?du=2012-01-01"

# Format invalide – retourne HTTP 400
curl "http://127.0.0.1:5000/contrevenants?du=01-01-2012&au=31-12-2013"
```

4. Consulter la documentation HTML de l'API :

Ouvrir `http://127.0.0.1:5000/doc` dans le navigateur.

## A5

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Lancer l'application :

```bash
python3 app.py
```

3. Ouvrir le navigateur à l'adresse `http://127.0.0.1:5000/`.

4. Dans la section **Recherche Ajax > Par période**, saisir deux dates, par exemple :

- **Date de début** : `2012-01-01`
- **Date de fin** : `2013-12-31`

5. Cliquer sur **Rechercher** et vérifier que le tableau des contrevenants s'affiche avec le nom de chaque établissement et son nombre de contraventions pour la période.

## A6

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Lancer l'application :

```bash
python3 app.py
```

3. Ouvrir le navigateur à l'adresse `http://127.0.0.1:5000/`.

4. Dans la section **Recherche Ajax > Par restaurant**, la liste déroulante se remplit automatiquement avec tous les restaurants (requête Ajax vers `/restaurants`).

5. Sélectionner un restaurant dans la liste, par exemple
   **YAMASA SUSHI**, puis cliquer sur **Rechercher**.

6. Vérifier que le tableau des infractions s'affiche avec la date, la
   description, l'adresse, le montant, le statut et la catégorie de chaque
   infraction.

## B1

### Comment tester

#### 1. Configurer le destinataire dans `config.yaml`

Éditer le fichier `config.yaml` à la racine du projet et renseigner les
paramètres SMTP ainsi que l'adresse destinataire :

```yaml
courriel:
  destinataire: votre@adresse.com
  expediteur: noreply@example.com
  sujet: 'Nouvelles contraventions alimentaires détectées'
  smtp_serveur: localhost # ou smtp.gmail.com, etc.
  smtp_port: 25
  tls: false
  smtp_utilisateur: ''
  smtp_mot_de_passe: ''
```

#### 2. Tester avec un serveur SMTP local

Lancer un serveur SMTP de débogage intégré à Python dans un terminal séparé :

```bash
python3 -m smtpd -n -c DebuggingServer localhost:1025
```

Puis adapter `config.yaml` :

```yaml
courriel:
  destinataire: test@example.com
  expediteur: noreply@example.com
  smtp_serveur: localhost
  smtp_port: 1025
  tls: false
```

#### 3. Vider partiellement la db pour simuler de nouvelles contraventions

```bash
python3 -c "
import sqlite3
conn = sqlite3.connect('db/violations.db')
conn.execute('DELETE FROM violations WHERE id_poursuite IN (SELECT id_poursuite FROM violations LIMIT 5)')
conn.commit(); conn.close()
print('5 violations supprimées.')
"
```

#### 4. Lancer l'importation

```bash
python3 import_data.py
```

La sortie indiquera le nombre de nouveaux établissements détectés et
confirmera l'envoi du courriel. Le serveur SMTP de débogage affichera
le contenu du message reçu.

#### 5. Vérifier que l'envoi n'a pas lieu sans nouvelles contraventions

Relancer immédiatement une deuxième fois :

```bash
python3 import_data.py
```

La sortie doit afficher `Aucune nouvelle contravention détectée.` et
aucun courriel n'est envoyé.

## C1

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Lancer l'application :

```bash
python3 app.py
```

3. Appeler le service REST :

```bash
curl http://127.0.0.1:5000/etablissements
```

La réponse est un tableau JSON trié du plus grand au plus petit nombre
d'infractions, par exemple :

```json
[
  { "etablissement": "Restaurant ABC", "nb_infractions": 10 },
  { "etablissement": "Restaurant DEF", "nb_infractions": 3 },
  { "etablissement": "Restaurant XYZ", "nb_infractions": 1 }
]
```

4. Consulter la documentation de l'endpoint sur `http://127.0.0.1:5000/doc`.

## C2

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Lancer l'application :

```bash
python3 app.py
```

3. Appeler le service REST XML :

```bash
curl http://127.0.0.1:5000/etablissements.xml
```

La réponse est un document XML UTF-8 trié du plus grand au plus petit nombre
d'infractions, par exemple :

```xml
<?xml version="1.0" encoding="UTF-8"?>
<etablissements>
  <etablissement>
    <nom>Restaurant ABC</nom>
    <nb_infractions>10</nb_infractions>
  </etablissement>
  <etablissement>
    <nom>Restaurant DEF</nom>
    <nb_infractions>3</nb_infractions>
  </etablissement>
  <etablissement>
    <nom>Restaurant XYZ</nom>
    <nb_infractions>1</nb_infractions>
  </etablissement>
</etablissements>
```

4. Consulter la documentation de l'endpoint sur `http://127.0.0.1:5000/doc`.

## C3

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Lancer l'application :

```bash
python3 app.py
```

3. Appeler le service REST CSV :

```bash
curl http://127.0.0.1:5000/etablissements.csv
```

La réponse est un fichier CSV UTF-8, par exemple :

```
etablissement,nb_infractions
Restaurant ABC,10
Restaurant DEF,3
Restaurant XYZ,1
```

4. Consulter la documentation de l'endpoint sur `http://127.0.0.1:5000/doc`.

## D1

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Installer les dépendances si ce n'est pas déjà fait :

```bash
pip install -r requirements.txt
```

3. Lancer l'application :

```bash
python3 app.py
```

4. Tester le service REST directement avec `curl` :

```bash
# Requête valide – retourne HTTP 201
curl -s -X POST http://127.0.0.1:5000/inspection \
  -H "Content-Type: application/json" \
  -d '{
    "etablissement": "Restaurant Le Test",
    "adresse": "456 rue Exemple",
    "ville": "Montréal",
    "date_visite": "2024-06-15",
    "nom_client": "Tremblay",
    "prenom_client": "Jean",
    "description": "Présence de rongeurs dans la salle à manger."
  }'

# Champ manquant – retourne HTTP 400
curl -s -X POST http://127.0.0.1:5000/inspection \
  -H "Content-Type: application/json" \
  -d '{"etablissement": "Test"}'

# Corps non-JSON – retourne HTTP 400
curl -s -X POST http://127.0.0.1:5000/inspection \
  -H "Content-Type: application/json" \
  -d 'pas du json'
```

5. Tester via le formulaire web :

   Ouvrir `http://127.0.0.1:5000/plainte` dans le navigateur, remplir tous
   les champs et cliquer sur **Soumettre la plainte**. Un message de succès
   s'affiche si la demande est acceptée.

6. Consulter la documentation de l'endpoint sur `http://127.0.0.1:5000/doc`.

## D2

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Lancer l'application :

```bash
python3 app.py
```

3. Créer d'abord une demande d'inspection pour obtenir un identifiant :

```bash
curl -s -X POST http://127.0.0.1:5000/inspection \
  -H "Content-Type: application/json" \
  -d '{
    "etablissement": "Restaurant À Supprimer",
    "adresse": "789 rue Test",
    "ville": "Montréal",
    "date_visite": "2024-07-01",
    "nom_client": "Dupont",
    "prenom_client": "Marie",
    "description": "Test de suppression."
  }'
```

4. Récupérer l'identifiant de la demande créée (ex : `1`) puis la supprimer :

```bash
# Suppression valide – retourne HTTP 200
curl -s -X DELETE http://127.0.0.1:5000/inspection/1

# Identifiant inexistant – retourne HTTP 404
curl -s -X DELETE http://127.0.0.1:5000/inspection/9999
```

5. Consulter la documentation de l'endpoint sur `http://127.0.0.1:5000/doc`.

## D3

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Lancer l'application :

```bash
python3 app.py
```

3. Ouvrir le navigateur à l'adresse `http://127.0.0.1:5000/`.

4. Dans la section **Recherche Ajax > Par période**, saisir une période qui
   retourne des résultats, par exemple :
   - **Date de début** : `2012-01-01`
   - **Date de fin** : `2013-12-31`

5. Vérifier que le tableau affiche maintenant les colonnes :
   `Business ID`, `Établissement`, `Propriétaire`, `Adresse`, `Ville`,
   `Nombre de contraventions` et `Actions`.

6. Tester la modification :
   - Cliquer sur **Modifier** sur une ligne.
   - Changer les champs du contrevenant puis cliquer sur **Enregistrer**.
   - Vérifier qu'un message de succès s'affiche.
   - Vérifier que la ligne du tableau est mise à jour immédiatement.

7. Tester la suppression :
   - Cliquer sur **Supprimer** sur une ligne.
   - Confirmer la suppression.
   - Vérifier qu'un message de succès s'affiche.
   - Vérifier que la ligne disparaît du tableau.

8. Vérifier la persistance après synchronisation :

```bash
python3 import_data.py
```

- Refaire la même recherche par période.
- Vérifier qu'un contrevenant supprimé ne réapparaît pas.
- Vérifier qu'un contrevenant modifié conserve ses nouvelles valeurs.

9. Vérifier la documentation de l'API sur `http://127.0.0.1:5000/doc`.

## D4 – Authentification Basic Auth pour D3

### Données d'authentification

| Champ             | Valeur     |
| ----------------- | ---------- |
| Nom d'utilisateur | `admin`    |
| Mot de passe      | `admin123` |

### Comment tester

1. S'assurer que la base de données est peuplée (voir A1 ci-dessus).

2. Lancer l'application :

```bash
python3 app.py
```

3. Tenter une suppression **sans** credentials (retourne HTTP 401) :

```bash
curl -s -X DELETE http://127.0.0.1:5000/contrevenant/1
```

4. Tenter une suppression **avec** credentials valides (retourne HTTP 200
   ou 404 si le contrevenant n'existe pas) :

```bash
curl -s -X DELETE http://127.0.0.1:5000/contrevenant/1 \
  -u admin:admin123
```

5. Tenter une modification **sans** credentials (retourne HTTP 401) :

```bash
curl -s -X PUT http://127.0.0.1:5000/contrevenant/1 \
  -H "Content-Type: application/json" \
  -d '{"etablissement": "Nouveau nom"}'
```

6. Tenter une modification **avec** credentials valides :

```bash
curl -s -X PUT http://127.0.0.1:5000/contrevenant/1 \
  -u admin:admin123 \
  -H "Content-Type: application/json" \
  -d '{"etablissement": "Nouveau nom"}'
```

7. Tenter avec des credentials invalides (retourne HTTP 401) :

```bash
curl -s -X DELETE http://127.0.0.1:5000/contrevenant/1 \
  -u admin:mauvais_mot_de_passe
```

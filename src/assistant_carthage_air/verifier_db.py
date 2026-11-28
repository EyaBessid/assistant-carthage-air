
import sqlite3

chemin = "src/assistant_carthage_air/data/carthage_air.sqlite"

connexion = sqlite3.connect(
    f"file:{chemin}?mode=ro",
    uri=True
)

curseur = connexion.cursor()

# Récupérer les tables
tables = curseur.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
""").fetchall()

print("========== TABLES DE LA BASE ==========")

for table in tables:
    nom_table = table[0]

    print(f"\nTable : {nom_table}")

    colonnes = curseur.execute(
        f'PRAGMA table_info("{nom_table}")'
    ).fetchall()

    for colonne in colonnes:
        print(f"  - {colonne[1]} ({colonne[2]})")

connexion.close()

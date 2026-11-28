
import json
import sqlite3
from pathlib import Path

from .outils import creer_outils


# ============================================================
# INITIALISATION
# ============================================================

PASSAGER_ID = "P1001"

print("=" * 60)
print("TESTS DES OUTILS - CARTHAGE AIR")
print("=" * 60)

outils = creer_outils(PASSAGER_ID)

# Récupérer les outils par leur nom
outils_dict = {outil.name: outil for outil in outils}


def executer_test(nom, fonction):
    """Exécuter un test et afficher son résultat."""
    print("\n" + "=" * 60)
    print(nom)
    print("=" * 60)

    try:
        resultat = fonction()
        print(resultat)
        print("\nTEST TERMINÉ")
    except Exception as erreur:
        print("ERREUR :", erreur)


# ============================================================
# TEST 1 : RECHERCHE DANS LA POLITIQUE
# ============================================================

def test_politique():
    return outils_dict["rechercher_politique"].invoke({
        "question": "Quelles sont les conditions de modification d'un billet ?"
    })


# ============================================================
# TEST 2 : CONSULTER LES VOLS DU PASSAGER
# ============================================================

def test_mes_vols():
    return outils_dict["consulter_mes_vols"].invoke({})


# ============================================================
# TEST 3 : RECHERCHER DES VOLS
# ============================================================

def test_recherche_vols():
    # Récupérer un trajet existant dans la base
    dossier = Path(__file__).parent
    chemin_db = dossier / "data" / "carthage_air.sqlite"

    connexion = sqlite3.connect(
        f"file:{chemin_db.as_posix()}?mode=ro",
        uri=True
    )

    try:
        ligne = connexion.execute("""
            SELECT origine, destination, date_depart
            FROM vols
            WHERE places_restantes > 0
            LIMIT 1
        """).fetchone()
    finally:
        connexion.close()

    if ligne is None:
        return "Aucun vol disponible dans la base pour effectuer le test."

    origine, destination, date_depart = ligne

    print("Trajet testé :", origine, "->", destination)
    print("Date :", date_depart)

    return outils_dict["rechercher_vols"].invoke({
        "origine": origine,
        "destination": destination,
        "date_depart": date_depart,
        "famille": "Light"
    })


# ============================================================
# TEST 4 : MÉTÉO
# ============================================================

def test_meteo():
    return outils_dict["meteo_destination"].invoke({
        "ville": "Paris"
    })


# ============================================================
# TEST 5 : CALCUL DU COÛT DE MODIFICATION
# ============================================================

def test_calcul():
    return outils_dict["calculer_cout_modification"].invoke({
        "famille": "Light",
        "ancien_prix": 250,
        "nouveau_prix": 300,
        "annulation_compagnie": False
    })


# ============================================================
# TESTS COMPLÉMENTAIRES DU CALCUL
# ============================================================

def test_vol_moins_cher():
    return outils_dict["calculer_cout_modification"].invoke({
        "famille": "Classic",
        "ancien_prix": 300,
        "nouveau_prix": 250,
        "annulation_compagnie": False
    })


def test_annulation_compagnie():
    return outils_dict["calculer_cout_modification"].invoke({
        "famille": "Light",
        "ancien_prix": 250,
        "nouveau_prix": 300,
        "annulation_compagnie": True
    })


# ============================================================
# EXÉCUTION DE TOUS LES TESTS
# ============================================================

executer_test("TEST 1 - RECHERCHE POLITIQUE", test_politique)

executer_test("TEST 2 - MES VOLS", test_mes_vols)

executer_test("TEST 3 - RECHERCHE DE VOLS", test_recherche_vols)

executer_test("TEST 4 - MÉTÉO DE PARIS", test_meteo)

executer_test("TEST 5 - CALCUL NORMAL", test_calcul)

executer_test("TEST 6 - NOUVEAU VOL MOINS CHER", test_vol_moins_cher)

executer_test("TEST 7 - ANNULATION PAR LA COMPAGNIE", test_annulation_compagnie)

print("\n" + "=" * 60)
print("TOUS LES TESTS ONT ÉTÉ EXÉCUTÉS")
print("=" * 60)

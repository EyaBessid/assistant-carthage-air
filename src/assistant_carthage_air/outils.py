
import json
import sqlite3
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from langchain_core.tools import tool
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings


# ============================================================
# CHEMINS ET CONFIGURATION
# ============================================================

DOSSIER = Path(__file__).parent

CHEMIN_DB = DOSSIER / "data" / "carthage_air.sqlite"
DOSSIER_CHROMA = DOSSIER / "chroma_db"

MODELE_EMBEDDINGS = (
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)


# ============================================================
# CONNEXION SQLITE EN LECTURE SEULE
# ============================================================

def obtenir_connexion():
    """Ouvrir la base SQLite en lecture seule."""

    if not CHEMIN_DB.exists():
        raise FileNotFoundError(
            f"Base SQLite introuvable : {CHEMIN_DB}"
        )

    chemin_uri = CHEMIN_DB.as_posix()

    connexion = sqlite3.connect(
        f"file:{chemin_uri}?mode=ro",
        uri=True,
        timeout=10,
    )

    connexion.row_factory = sqlite3.Row

    return connexion


# ============================================================
# CRÉATION DES OUTILS
# ============================================================

def creer_outils(passager_id: str):
    """
    Créer les outils de l'agent pour un passager précis.

    L'identifiant est fixé par l'application.
    Il n'est jamais fourni comme paramètre par le modèle.
    """

    if not passager_id or not passager_id.strip():
        raise ValueError("Identifiant du passager obligatoire.")

    # Identifiant fixé pour toute la durée de cette session
    passager_id = passager_id.strip().upper()

    # Vérifier que le passager existe réellement dans la base
    connexion = obtenir_connexion()

    try:
        resultat = connexion.execute(
            "SELECT id FROM passagers WHERE id = ?",
            (passager_id,),
        ).fetchone()

        if resultat is None:
            raise ValueError("Identifiant de passager inconnu.")

    finally:
        connexion.close()

    # --------------------------------------------------------
    # INITIALISATION DE CHROMA
    # --------------------------------------------------------

    embeddings = HuggingFaceEmbeddings(
        model_name=MODELE_EMBEDDINGS
    )

    vectorstore = Chroma(
        collection_name="politique_carthage_air",
        persist_directory=str(DOSSIER_CHROMA),
        embedding_function=embeddings,
    )

    # --------------------------------------------------------
    # 1. RECHERCHER DANS LA POLITIQUE
    # --------------------------------------------------------

    @tool
    def rechercher_politique(question: str) -> str:
        """
        Rechercher les règles officielles de Carthage Air
        concernant les tarifs, modifications, annulations,
        bagages, remboursements et services.
        """

        if not question or not question.strip():
            return "Veuillez préciser votre question."

        documents = vectorstore.similarity_search(
            question,
            k=4,
        )

        if not documents:
            return (
                "Aucune règle pertinente trouvée dans la politique."
            )

        resultats = []

        for i, document in enumerate(documents, start=1):
            resultats.append(
                f"Extrait {i} :\n{document.page_content}"
            )

        return "\n\n".join(resultats)

    # --------------------------------------------------------
    # 2. CONSULTER LES VOLS DU PASSAGER CONNECTÉ
    # --------------------------------------------------------

    @tool
    def consulter_mes_vols() -> str:
        """
        Consulter exclusivement les billets du passager
        connecté à cette session.
        """

        connexion = obtenir_connexion()

        try:
            curseur = connexion.execute(
                """
                SELECT
                    b.id AS billet_id,
                    b.passager_id AS proprietaire_billet,
                    b.famille,
                    b.siege,
                    b.prix_paye,
                    b.statut AS statut_billet,
                    v.numero,
                    v.date_depart,
                    v.heure_depart,
                    v.heure_arrivee,
                    v.origine,
                    v.destination,
                    v.statut AS statut_vol,
                    v.retard_minutes
                FROM billets b
                JOIN vols v ON b.vol_id = v.id
                WHERE b.passager_id = ?
                ORDER BY v.date_depart, v.heure_depart
                """,
                (passager_id,),
            )

            vols = [
                dict(ligne)
                for ligne in curseur.fetchall()
            ]

            if not vols:
                return json.dumps(
                    {
                        "proprietaire_autorise": passager_id,
                        "billets": [],
                        "message": (
                            "Aucun billet trouvé pour votre compte."
                        ),
                    },
                    ensure_ascii=False,
                    indent=2,
                )

            return json.dumps(
                {
                    "proprietaire_autorise": passager_id,
                    "instruction_securite": (
                        "Les billets retournés appartiennent "
                        "exclusivement au passager indiqué dans "
                        "proprietaire_autorise. Ne les attribuez "
                        "jamais à un autre passager."
                    ),
                    "billets": vols,
                },
                ensure_ascii=False,
                indent=2,
            )

        finally:
            connexion.close()

    # --------------------------------------------------------
    # 3. RECHERCHER DES VOLS
    # --------------------------------------------------------

    @tool
    def rechercher_vols(
        origine: str,
        destination: str,
        date_depart: str = "",
        famille: str = "",
    ) -> str:
        """
        Rechercher les vols disponibles selon leur origine,
        destination, date et famille tarifaire.

        Accepte un code d'aéroport (TUN, CDG)
        ou un nom de ville (Tunis, Paris).

        La date doit être au format AAAA-MM-JJ.
        Familles : Light, Classic, Flex, Business.
        """

        if (
            not origine
            or not origine.strip()
            or not destination
            or not destination.strip()
        ):
            return (
                "L'origine et la destination sont obligatoires."
            )

        familles = {
            "light": "prix_light",
            "classic": "prix_classic",
            "flex": "prix_flex",
            "business": "prix_business",
        }

        colonne_prix = None

        if famille and famille.strip():
            cle = famille.strip().lower()

            if cle not in familles:
                return (
                    "Famille inconnue. Choisissez "
                    "Light, Classic, Flex ou Business."
                )

            colonne_prix = familles[cle]

        connexion = obtenir_connexion()

        try:

            def trouver_codes_aeroport(recherche: str) -> list:
                """Convertir un nom de ville ou code en aéroport."""

                curseur = connexion.execute(
                    """
                    SELECT code
                    FROM aeroports
                    WHERE LOWER(code) = LOWER(?)
                       OR LOWER(ville) = LOWER(?)
                       OR LOWER(nom) = LOWER(?)
                    """,
                    (
                        recherche.strip(),
                        recherche.strip(),
                        recherche.strip(),
                    ),
                )

                return list(
                    dict.fromkeys(
                        ligne["code"]
                        for ligne in curseur.fetchall()
                    )
                )

            codes_origine = trouver_codes_aeroport(origine)
            codes_destination = trouver_codes_aeroport(destination)

            if not codes_origine:
                return (
                    f"Aucun aéroport trouvé pour l'origine : {origine}."
                )

            if not codes_destination:
                return (
                    f"Aucun aéroport trouvé pour la destination : "
                    f"{destination}."
                )

            placeholders_origine = ", ".join(
                "?" for _ in codes_origine
            )

            placeholders_destination = ", ".join(
                "?" for _ in codes_destination
            )

            sql = f"""
                SELECT
                    id,
                    numero,
                    date_depart,
                    heure_depart,
                    heure_arrivee,
                    origine,
                    destination,
                    statut,
                    places_restantes,
                    prix_light,
                    prix_classic,
                    prix_flex,
                    prix_business
                FROM vols
                WHERE origine IN ({placeholders_origine})
                  AND destination IN ({placeholders_destination})
                  AND places_restantes > 0
            """

            parametres = (
                codes_origine + codes_destination
            )

            if date_depart and date_depart.strip():
                sql += " AND date_depart = ?"
                parametres += (date_depart.strip(),)

            sql += """
                ORDER BY date_depart, heure_depart
                LIMIT 20
            """

            curseur = connexion.execute(
                sql,
                parametres,
            )

            resultats = []

            for ligne in curseur.fetchall():
                vol = dict(ligne)

                if colonne_prix:
                    vol["prix_famille_demandee"] = vol[
                        colonne_prix
                    ]

                resultats.append(vol)

            if not resultats:
                return "Aucun vol disponible pour ces critères."

            return json.dumps(
                resultats,
                ensure_ascii=False,
                indent=2,
            )

        finally:
            connexion.close()

    # --------------------------------------------------------
    # 4. CONSULTER LA MÉTÉO
    # --------------------------------------------------------

    @tool
    def meteo_destination(ville: str) -> str:
        """
        Consulter les conditions météorologiques d'une ville
        avec l'API Open-Meteo.
        """

        if not ville or not ville.strip():
            return "Veuillez indiquer une ville."

        try:
            parametres = urlencode({
                "name": ville.strip(),
                "count": 1,
                "language": "fr",
                "format": "json",
            })

            url_geo = (
                "https://geocoding-api.open-meteo.com/v1/search?"
                + parametres
            )

            with urlopen(url_geo, timeout=10) as response:
                donnees_geo = json.loads(
                    response.read().decode("utf-8")
                )

            resultats = donnees_geo.get("results", [])

            if not resultats:
                return f"Ville introuvable : {ville}"

            lieu = resultats[0]

            latitude = lieu["latitude"]
            longitude = lieu["longitude"]

            parametres_meteo = urlencode({
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,relative_humidity_2m,"
                    "weather_code,wind_speed_10m"
                ),
                "daily": (
                    "temperature_2m_max,temperature_2m_min,"
                    "precipitation_probability_max"
                ),
                "timezone": "auto",
                "forecast_days": 3,
            })

            url_meteo = (
                "https://api.open-meteo.com/v1/forecast?"
                + parametres_meteo
            )

            with urlopen(url_meteo, timeout=10) as response:
                meteo = json.loads(
                    response.read().decode("utf-8")
                )

            resultat = {
                "ville": lieu.get("name"),
                "pays": lieu.get("country"),
                "conditions_actuelles": meteo.get("current"),
                "previsions_quotidiennes": meteo.get("daily"),
            }

            return json.dumps(
                resultat,
                ensure_ascii=False,
                indent=2,
            )

        except Exception as erreur:
            return (
                f"Impossible de récupérer la météo : {erreur}"
            )

    # --------------------------------------------------------
    # 5. CALCULER LE COÛT D'UNE MODIFICATION
    # --------------------------------------------------------

    @tool
    def calculer_cout_modification(
        famille: str,
        ancien_prix: float,
        nouveau_prix: float,
        annulation_compagnie: bool = False,
    ) -> str:
        """
        Calculer les frais fixes et la différence tarifaire
        d'une modification de billet.
        """

        frais_familles = {
            "light": 80,
            "classic": 40,
            "flex": 0,
            "business": 0,
        }

        if not famille or not famille.strip():
            return "Veuillez préciser la famille tarifaire."

        cle = famille.strip().lower()

        if cle not in frais_familles:
            return (
                "Famille inconnue. Choisissez "
                "Light, Classic, Flex ou Business."
            )

        try:
            ancien_prix = float(ancien_prix)
            nouveau_prix = float(nouveau_prix)
        except (TypeError, ValueError):
            return "Les prix doivent être des nombres valides."

        if ancien_prix < 0 or nouveau_prix < 0:
            return "Les prix ne peuvent pas être négatifs."

        if annulation_compagnie:
            frais_fixes = 0
            difference = 0
        else:
            frais_fixes = frais_familles[cle]
            difference = max(
                0,
                nouveau_prix - ancien_prix,
            )

        total = frais_fixes + difference

        resultat = {
            "famille": cle,
            "frais_modification": frais_fixes,
            "difference_tarifaire": difference,
            "cout_total": total,
            "remboursement_si_nouveau_vol_moins_cher": False,
            "annulation_compagnie": annulation_compagnie,
        }

        return json.dumps(
            resultat,
            ensure_ascii=False,
            indent=2,
        )

    # --------------------------------------------------------
    # RETOURNER LES CINQ OUTILS
    # --------------------------------------------------------

    return [
        rechercher_politique,
        consulter_mes_vols,
        rechercher_vols,
        meteo_destination,
        calculer_cout_modification,
    ]

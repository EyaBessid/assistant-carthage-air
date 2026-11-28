
from pathlib import Path
import pymupdf4llm

DOSSIER = Path(__file__).parent / "data"

SOURCE = DOSSIER / "politique_carthage_air.md"
TEMP_PDF = DOSSIER / "politique_original.pdf"
SORTIE = DOSSIER / "politique_convertie.md"

# Renommer temporairement le PDF
SOURCE.rename(TEMP_PDF)

try:
    # Convertir le PDF en Markdown
    texte = pymupdf4llm.to_markdown(str(TEMP_PDF))

    # Enregistrer le résultat
    SORTIE.write_text(texte, encoding="utf-8")

    # Remplacer l'ancien fichier
    SORTIE.replace(SOURCE)

    print("Conversion terminée avec succès !")
    print("Nombre de caractères :", len(texte))

except Exception:
    TEMP_PDF.rename(SOURCE)
    raise

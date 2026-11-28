
from pathlib import Path

from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma


# Chemins des fichiers
DOSSIER = Path(__file__).parent
FICHIER_POLITIQUE = DOSSIER / "data" / "politique_carthage_air.md"
DOSSIER_CHROMA = DOSSIER / "chroma_db"

# Modèle d'embeddings multilingue
MODELE_EMBEDDINGS = (
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)


def charger_politique():
    """Lire le document de politique."""

    if not FICHIER_POLITIQUE.exists():
        raise FileNotFoundError(
            f"Document introuvable : {FICHIER_POLITIQUE}"
        )

    contenu = FICHIER_POLITIQUE.read_text(encoding="utf-8")

    if not contenu.strip():
        raise ValueError("Le document de politique est vide.")

    return contenu


def decouper_document(contenu):
    """Découper le document Markdown en chunks."""

    separateurs = [
        ("#", "section"),
        ("##", "sous_section"),
    ]

    markdown_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=separateurs,
        strip_headers=False,
    )

    sections = markdown_splitter.split_text(contenu)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=150,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = text_splitter.split_documents(sections)

    return chunks


def creer_index():
    """Créer la base vectorielle Chroma."""

    print("1. Lecture du document...")
    contenu = charger_politique()

    print("2. Découpage du document...")
    chunks = decouper_document(contenu)

    if not chunks:
        raise ValueError("Aucun morceau de texte n'a été créé.")

    print(f"Nombre de chunks : {len(chunks)}")

    print("3. Chargement du modèle d'embeddings...")
    embeddings = HuggingFaceEmbeddings(
        model_name=MODELE_EMBEDDINGS
    )

    print("4. Création de la base Chroma...")

    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=str(DOSSIER_CHROMA),
        collection_name="politique_carthage_air",
    )

    print("\nIndexation terminée avec succès !")
    print(f"Base Chroma : {DOSSIER_CHROMA}")


if __name__ == "__main__":
    creer_index()

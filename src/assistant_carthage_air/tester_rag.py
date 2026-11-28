
from .outils import creer_outils

outils = creer_outils("P001")

outil_politique = next(
    outil for outil in outils
    if outil.name == "rechercher_politique"
)

question = "Quelles sont les conditions de modification d'un billet ?"

print("Question :", question)
print("\nRésultat de la recherche dans Chroma :\n")

resultat = outil_politique.invoke({
    "question": question
})

print(resultat)

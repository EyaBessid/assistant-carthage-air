
from .agent import creer_agent

# Passager connecté pour les tests
PASSAGER_ID = "P1001"

print("=" * 60)
print("TEST DE CONVERSATION - CARTHAGE AIR")
print("=" * 60)

agent = creer_agent(PASSAGER_ID)

questions = [
    "Quels sont mes prochains vols ?",
    "Quelles sont les conditions de modification d'un billet ?",
    "Quels vols sont disponibles entre Tunis et Paris le 28 novembre 2026 ?",
    "Quel temps fait-il actuellement à Paris ?",
    "Combien coûte la modification d'un billet Light si le nouveau vol coûte 300 DT au lieu de 250 DT ?"
]

for question in questions:
    print("\n" + "=" * 60)
    print("CLIENT :", question)
    print("=" * 60)

    resultat = agent.invoke({
        "messages": [
            {"role": "user", "content": question}
        ]
    })

    print("\nCARTHAGE AIR :")
    print(resultat["messages"][-1].content)

print("\n" + "=" * 60)
print("FIN DES TESTS DE CONVERSATION")
print("=" * 60)

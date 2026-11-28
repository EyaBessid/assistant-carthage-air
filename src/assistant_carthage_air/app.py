
import re
import streamlit as st

from assistant_carthage_air.agent import creer_agent


# ============================================================
# CONFIGURATION DE LA PAGE
# ============================================================

st.set_page_config(
    page_title="Carthage Air - Assistant client",
    page_icon="✈️",
    layout="centered",
)


# ============================================================
# INITIALISATION DE LA SESSION
# ============================================================

if "passager_id" not in st.session_state:
    st.session_state.passager_id = ""

if "agent" not in st.session_state:
    st.session_state.agent = None

if "messages" not in st.session_state:
    st.session_state.messages = []


# ============================================================
# ESPACE CLIENT
# ============================================================

with st.sidebar:

    st.header("👤 Espace client")

    identifiant_saisi = st.text_input(
        "Identifiant du passager",
        value=st.session_state.passager_id,
        placeholder="Exemple : P1001",
    )

    if st.button(
        "Se connecter",
        use_container_width=True,
    ):

        identifiant = identifiant_saisi.strip().upper()

        if not identifiant:
            st.error("Veuillez saisir votre identifiant.")

        else:
            try:
                with st.spinner(
                    "Chargement de votre assistant..."
                ):
                    nouvel_agent = creer_agent(identifiant)

                st.session_state.passager_id = identifiant
                st.session_state.agent = nouvel_agent
                st.session_state.messages = []

                st.rerun()

            except Exception as erreur:
                st.error(
                    f"Impossible de se connecter : {erreur}"
                )

    if st.session_state.passager_id:

        st.success(
            f"Passager connecté : {st.session_state.passager_id}"
        )

        if st.button(
            "Se déconnecter",
            use_container_width=True,
        ):
            st.session_state.passager_id = ""
            st.session_state.agent = None
            st.session_state.messages = []

            st.rerun()


# ============================================================
# TITRE ET PRÉSENTATION
# ============================================================

st.title("✈️ Carthage Air")

st.subheader("Votre assistant virtuel")

st.write(
    "Bonjour ! Je suis l'assistant virtuel de Carthage Air. "
    "Je peux vous aider concernant vos vols, les modifications, "
    "les tarifs et la météo."
)

st.divider()


# ============================================================
# ESPACE DE CONVERSATION
# ============================================================

if st.session_state.agent is None:

    st.info(
        "Veuillez vous connecter depuis le menu à gauche "
        "pour commencer la conversation."
    )

else:

    st.success(
        "Vous êtes connecté. Posez votre question !"
    )

    # --------------------------------------------------------
    # AFFICHER L'HISTORIQUE
    # --------------------------------------------------------

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # --------------------------------------------------------
    # SAISIE DE LA QUESTION
    # --------------------------------------------------------

    question = st.chat_input(
        "Écrivez votre question ici..."
    )

    if question:

        passager_connecte = st.session_state.passager_id

        # Ajouter la question de l'utilisateur à l'historique
        st.session_state.messages.append({
            "role": "user",
            "content": question,
        })

        with st.chat_message("user"):
            st.markdown(question)

        # ----------------------------------------------------
        # CONTRÔLE DES IDENTIFIANTS DE PASSAGERS
        # ----------------------------------------------------

        identifiants_mentions = re.findall(
            r"\bP\d{4,}\b",
            question.upper(),
        )

        identifiants_non_autorises = [
            identifiant
            for identifiant in identifiants_mentions
            if identifiant != passager_connecte
        ]

        if identifiants_non_autorises:

            reponse = (
                "Je suis désolé, mais pour des raisons de "
                "confidentialité, je peux uniquement consulter "
                "les billets du passager connecté à cette session."
            )

            with st.chat_message("assistant"):
                st.markdown(reponse)

            st.session_state.messages.append({
                "role": "assistant",
                "content": reponse,
            })

        else:

            # ------------------------------------------------
            # APPEL DE L'AGENT AVEC L'HISTORIQUE
            # ------------------------------------------------

            with st.chat_message("assistant"):

                with st.spinner(
                    "Carthage Air prépare votre réponse..."
                ):

                    try:

                        historique = [
                            {
                                "role": message["role"],
                                "content": message["content"],
                            }
                            for message in st.session_state.messages
                        ]

                        resultat = st.session_state.agent.invoke({
                            "messages": historique
                        })

                        reponse = resultat["messages"][-1].content

                        if not reponse:
                            reponse = (
                                "Désolé, je n'ai pas pu générer "
                                "une réponse. Veuillez réessayer."
                            )

                        st.markdown(reponse)

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": reponse,
                        })

                    except Exception as erreur:

                        st.error(
                            "Une erreur est survenue lors du "
                            f"traitement de votre demande : {erreur}"
                        )

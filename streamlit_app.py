import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="LexPen-AI", page_icon="⚖️")
st.title("⚖️ LexPen-AI")
st.caption(
    "Assistant d'orientation pénale créé par **Kadiatou Poudiougou**, juriste "
    "(Master 2 Droit répressif économique, Université de Bordeaux)."
)
st.info(
    "**Avertissement** – Je suis une intelligence artificielle, je peux faire des erreurs. "
    "Je donne de l'information juridique générale et je vous oriente ; je ne remplace "
    "ni la police, ni la justice, ni un avocat. **En cas de danger, appelez le 17 ou le 112.** "
    "N'indiquez ni nom, ni adresse, ni numéro de compte. Réponses fondées sur le droit français. "
    "Si vous joignez un document ou une photo (PDF, image, texte), masquez d'abord les "
    "informations personnelles (nom, adresse, IBAN, pièce d'identité)."
)
with st.expander("À propos de LexPen-AI"):
    st.markdown(
        "**Conception** : Kadiatou Poudiougou, juriste, diplômée du Master 2 Droit répressif "
        "économique de l'Université de Bordeaux, autrice de « Sans piston ».\n\n"
        "**Mission** : aider les victimes, témoins, lanceurs d'alerte et étudiants en droit "
        "à comprendre les infractions pénales et à trouver la bonne démarche.\n\n"
        "**Technologie** : modèle d'IA Google Gemini. "
        "**Hébergement** : Streamlit Community Cloud.\n\n"
        "LexPen-AI fournit une information générale et ne constitue pas une consultation juridique."
    )

# Limites pour les fichiers joints
TYPES_ACCEPTES = ["pdf", "png", "jpg", "jpeg", "webp", "txt"]
TAILLE_MAX_MO = 5
NB_MAX_FICHIERS = 3
TYPES_MIME = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "txt": "text/plain",
}


@st.cache_resource
def client_gemini():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


MODELE = st.secrets.get("MODEL_NAME", "gemini-3.8-flash")
SECOURS = "gemini-3.5-flash-lite"
MODELES = [MODELE] if MODELE == SECOURS else [MODELE, SECOURS]
INSTRUCTIONS = st.secrets.get("SYSTEM_PROMPT", "Tu es LexPen-AI.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

saisie = st.chat_input(
    "Décrivez votre situation ou posez votre question…",
    accept_file="multiple",
    file_type=TYPES_ACCEPTES,
)

if saisie:
    texte = (saisie.text or "").strip()
    fichiers = list(saisie.files or [])

    # Vérifications sur les fichiers joints
    erreur_fichier = None
    if len(fichiers) > NB_MAX_FICHIERS:
        erreur_fichier = f"Vous pouvez joindre {NB_MAX_FICHIERS} fichiers au maximum par message."
    elif any(f.size > TAILLE_MAX_MO * 1024 * 1024 for f in fichiers):
        erreur_fichier = f"Chaque fichier doit faire {TAILLE_MAX_MO} Mo au maximum."

    if erreur_fichier:
        st.warning(erreur_fichier)
    elif not texte and not fichiers:
        pass
    else:
        if not texte:
            texte = "Voici un document. Peux-tu l'analyser et m'orienter ?"

        noms = [f.name for f in fichiers]
        affichage = texte
        if noms:
            affichage += "\n\n📎 " + ", ".join(noms)

        # L'historique ne garde que le texte (et le nom des fichiers) pour rester léger
        st.session_state.messages.append({"role": "user", "content": affichage})
        with st.chat_message("user"):
            st.markdown(affichage)

        # Construction du contenu envoyé au modèle
        contenus = []
        for m in st.session_state.messages[:-1]:
            role = "user" if m["role"] == "user" else "model"
            contenus.append(
                types.Content(role=role, parts=[types.Part.from_text(text=m["content"])])
            )

        parties = [types.Part.from_text(text=texte)]
        for f in fichiers:
            extension = f.name.rsplit(".", 1)[-1].lower()
            mime = TYPES_MIME.get(extension, f.type or "application/octet-stream")
            parties.append(types.Part.from_bytes(data=f.getvalue(), mime_type=mime))
        contenus.append(types.Content(role="user", parts=parties))

        def flux(modele):
            for morceau in client_gemini().models.generate_content_stream(
                model=modele,
                contents=contenus,
                config=types.GenerateContentConfig(system_instruction=INSTRUCTIONS),
            ):
                if morceau.text:
                    yield morceau.text

        with st.chat_message("assistant"):
            reponse = None
            for modele in MODELES:
                try:
                    reponse = st.write_stream(flux(modele))
                    break
                except Exception:
                    continue
            if reponse is None:
                reponse = (
                    "Désolée, LexPen-AI est momentanément indisponible. "
                    "En cas de danger, appelez le 17 ou le 112. "
                    "Réessayez dans quelques minutes."
                )
                st.markdown(reponse)

        st.session_state.messages.append({"role": "assistant", "content": reponse})

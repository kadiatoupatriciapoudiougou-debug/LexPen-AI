import time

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
    "N'indiquez ni nom, ni adresse, ni numéro de compte. Réponses fondées sur le droit français."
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


@st.cache_resource
def client_gemini():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


MODELE = st.secrets.get("MODEL_NAME", "gemini-3.8-flash")
LEGER, STANDARD = "gemini-3.5-flash-lite", "gemini-3.8-flash"
# Le secours est toujours un modèle différent du principal.
SECOURS = STANDARD if MODELE == LEGER else LEGER
# Ordre des essais : modèle principal, secours, puis une seconde tentative de chacun.
ESSAIS = [(MODELE, 0), (SECOURS, 1), (MODELE, 3), (SECOURS, 5)]
MAX_MESSAGES = 12  # nombre de messages récents envoyés à l'IA
INSTRUCTIONS = st.secrets.get("SYSTEM_PROMPT", "Tu es LexPen-AI.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

question = st.chat_input("Décrivez votre situation ou posez votre question…")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    # On n'envoie à l'IA ni les messages d'erreur, ni les échanges trop anciens.
    utiles = [m for m in st.session_state.messages if not m.get("erreur")][-MAX_MESSAGES:]
    while utiles and utiles[0]["role"] != "user":
        utiles.pop(0)
    contenus = [
        types.Content(
            role="model" if m["role"] == "assistant" else "user",
            parts=[types.Part(text=m["content"])],
        )
        for m in utiles
    ]

    with st.chat_message("assistant"):
        zone = st.empty()
        reponse, partielle, code = "", "", "inconnu"
        for modele, pause in ESSAIS:
            if pause:
                zone.markdown("_Un instant, je reprends ma réponse…_")
                time.sleep(pause)
            texte = ""
            try:
                for morceau in client_gemini().models.generate_content_stream(
                    model=modele,
                    contents=contenus,
                    config=types.GenerateContentConfig(system_instruction=INSTRUCTIONS),
                ):
                    if morceau.text:
                        texte += morceau.text
                        zone.markdown(texte + " ▌")
                if texte:
                    reponse = texte
                    break
                code = "réponse vide"
            except Exception as erreur:
                code = str(getattr(erreur, "code", None) or type(erreur).__name__)
                # Visible uniquement par vous, dans « Manage app ».
                print(f"[LexPen-AI] {modele} : {type(erreur).__name__} : {erreur}", flush=True)
            if len(texte) > len(partielle):
                partielle = texte

        echec = not reponse
        if echec:
            avis = (
                "LexPen-AI est momentanément indisponible. "
                "**En cas de danger, appelez le 17 ou le 112.** "
                f"Réessayez dans quelques minutes. (code : {code})"
            )
            if partielle:
                reponse = f"{partielle}\n\n---\n\n**Réponse interrompue, donc incomplète.** {avis}"
            else:
                reponse = f"Désolée, {avis}"
        zone.markdown(reponse)

    st.session_state.messages.append(
        {"role": "assistant", "content": reponse, "erreur": echec}
    )

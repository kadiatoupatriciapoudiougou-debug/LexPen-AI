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
SECOURS = "gemini-3.5-flash-lite"
MODELES = [MODELE] if MODELE == SECOURS else [MODELE, SECOURS]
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

    contenus = [
        types.Content(
            role="model" if m["role"] == "assistant" else "user",
            parts=[types.Part(text=m["content"])],
        )
        for m in st.session_state.messages
    ]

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
        if not reponse:
            reponse = (
                "Désolée, LexPen-AI est momentanément indisponible. "
                "En cas de danger, appelez le 17 ou le 112. Réessayez dans quelques minutes."
            )
            st.markdown(reponse)

    st.session_state.messages.append({"role": "assistant", "content": reponse})

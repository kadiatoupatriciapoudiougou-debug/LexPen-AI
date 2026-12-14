import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="LexPen-AI", page_icon="⚖️")
st.title("⚖️ LexPen-AI")
st.caption(
    "Assistant d'orientation pénale pour victimes, témoins, lanceurs d'alerte "
    "et étudiants en droit. Je suis une IA, je peux me tromper. "
    "N'indiquez ni nom, ni adresse, ni numéro de compte. En cas de danger : 17 ou 112."
)


@st.cache_resource
def client_gemini():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


MODELE = st.secrets.get("MODEL_NAME", "gemini-3.8-flash")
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

    with st.chat_message("assistant"):
        try:
            def flux():
                for morceau in client_gemini().models.generate_content_stream(
                    model=MODELE,
                    contents=contenus,
                    config=types.GenerateContentConfig(system_instruction=INSTRUCTIONS),
                ):
                    if morceau.text:
                        yield morceau.text

            reponse = st.write_stream(flux())
        except Exception as erreur:
            reponse = (
                "Désolée, LexPen-AI est momentanément indisponible. "
                "En cas de danger, appelez le 17 ou le 112. Réessayez dans quelques minutes."
            )
            st.markdown(reponse)
            st.caption(f"Détail technique (temporaire) : modèle {MODELE} – {type(erreur).__name__} : {erreur}")

    st.session_state.messages.append({"role": "assistant", "content": reponse})

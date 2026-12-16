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
    # Un modèle qui ne répond pas est abandonné au bout de 40 secondes.
    return genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"],
        http_options=types.HttpOptions(timeout=40_000),
    )


MODELE = st.secrets.get("MODEL_NAME", "gemini-3.5-flash-lite")
# Si un modèle est saturé, LexPen-AI passe au suivant, puis refait un tour.
MODELES = list(dict.fromkeys(
    [MODELE, "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"]
))
ESSAIS = [(m, 1 if i else 0) for i, m in enumerate(MODELES)] + [(m, 4) for m in MODELES]
DUREE_MAX = 90  # secondes, au-delà on ne lance plus de nouvel essai
MAX_MESSAGES = 12  # nombre de messages récents envoyés à l'IA
INSTRUCTIONS = st.secrets.get("SYSTEM_PROMPT", "Tu es LexPen-AI.")

SUITE = (
    "Ta réponse a été coupée par un incident technique. Reprends exactement là où elle "
    "s'arrête, sans rien répéter, sans introduction et sans signaler la coupure."
)

if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.occupe = False


def envoyer():
    st.session_state.question = st.session_state.saisie
    st.session_state.occupe = True


def message(role, texte):
    return types.Content(role=role, parts=[types.Part(text=texte)])

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# La saisie est bloquée pendant la réponse : un nouvel envoi l'interromprait.
st.chat_input(
    "Décrivez votre situation ou posez votre question…",
    key="saisie",
    disabled=st.session_state.occupe,
    on_submit=envoyer,
)
question = st.session_state.pop("question", None)

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    # On n'envoie à l'IA ni les messages d'erreur, ni les échanges trop anciens.
    utiles = [m for m in st.session_state.messages if not m.get("erreur")][-MAX_MESSAGES:]
    while utiles and utiles[0]["role"] != "user":
        utiles.pop(0)
    contenus = [
        message("model" if m["role"] == "assistant" else "user", m["content"])
        for m in utiles
    ]

    with st.chat_message("assistant"):
        zone = st.empty()
        texte, codes, complet = "", [], False
        debut = time.monotonic()
        try:
            zone.markdown("_Je prépare ma réponse…_")
            for modele, pause in ESSAIS:
                if time.monotonic() - debut > DUREE_MAX:
                    break
                if pause:
                    zone.markdown(texte + "\n\n_Un instant, je continue ma réponse…_")
                    time.sleep(pause)
                # Si une partie est déjà écrite, on demande la suite au lieu de recommencer.
                demande = contenus
                if texte:
                    demande = contenus + [message("model", texte), message("user", SUITE)]
                avant = texte
                try:
                    for morceau in client_gemini().models.generate_content_stream(
                        model=modele,
                        contents=demande,
                        config=types.GenerateContentConfig(system_instruction=INSTRUCTIONS),
                    ):
                        if morceau.text:
                            texte += morceau.text
                            zone.markdown(texte + " ▌")
                    if texte != avant:
                        complet = True
                        break
                    codes.append("réponse vide")
                except Exception as erreur:
                    codes.append(str(getattr(erreur, "code", None) or type(erreur).__name__))
                    # Visible uniquement par vous, dans « Manage app ».
                    print(f"[LexPen-AI] {modele} : {type(erreur).__name__} : {erreur}", flush=True)
                    # On repart de la dernière ligne entière, pour une reprise propre.
                    nouveau = texte[len(avant):]
                    texte = avant + nouveau[: nouveau.rfind("\n") + 1]

            if not complet:
                avis = (
                    "LexPen-AI est momentanément indisponible. "
                    "**En cas de danger, appelez le 17 ou le 112.** "
                    f"Réessayez dans quelques minutes. (code : {', '.join(dict.fromkeys(codes))})"
                )
                if texte:
                    texte += f"\n\n---\n\n**Réponse interrompue, donc incomplète.** {avis}"
                else:
                    texte = f"Désolée, {avis}"
            zone.markdown(texte)
            st.session_state.messages.append(
                {"role": "assistant", "content": texte, "erreur": not complet}
            )
        finally:
            st.session_state.occupe = False
    st.rerun()

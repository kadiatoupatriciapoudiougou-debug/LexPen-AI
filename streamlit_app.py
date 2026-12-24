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
    "N'indiquez ni nom, ni adresse, ni numéro de compte. Réponses fondées sur le droit du pays choisi (à vérifier auprès des sources officielles). "
    "Vous pouvez joindre un document, une photo, un message vocal ou une courte vidéo : "
    "masquez d'abord les informations personnelles (nom, adresse, IBAN, pièce d'identité) "
    "et évitez de prononcer votre nom ou votre adresse."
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

PAYS = [
    "🇫🇷 France", "🇲🇱 Mali", "🇸🇳 Sénégal", "🇨🇮 Côte d'Ivoire", "🇨🇲 Cameroun",
    "🇧🇫 Burkina Faso", "🇬🇳 Guinée", "🇳🇪 Niger", "🇹🇬 Togo", "🇧🇯 Bénin",
    "🇨🇬 Congo (Brazzaville)", "🇨🇩 Congo (RDC)", "🇬🇦 Gabon",
    "🇲🇦 Maroc", "🇩🇿 Algérie", "🇹🇳 Tunisie",
    "🇧🇪 Belgique", "🇨🇭 Suisse", "🇱🇺 Luxembourg", "🇨🇦 Canada",
    "🌍 Autre pays (précisez-le dans votre message)",
]
pays = st.selectbox("Dans quel pays les faits se sont-ils produits (droit applicable) ?", PAYS)
EN_FRANCE = "France" in pays
EN_MALI = "Mali" in pays
NOM_PAYS = pays.split(" ", 1)[1]

if EN_MALI:
    st.markdown(
        "🚨 **Urgence ?** [📞 Police 101](tel:101) · [🚒 Pompiers 122](tel:122) · "
        "[Garde Nationale 145](tel:145) · [📞 Ligne verte violences faites aux femmes 80 333 (à vérifier)](tel:80333)"
    )
elif EN_FRANCE:
    st.markdown(
        "🚨 **Urgence ?** [📞 17](tel:17) · [📞 112](tel:112) · "
        "[📞 3919 violences conjugales](tel:3919) · [📞 119 enfance en danger](tel:119)"
    )
else:
    st.markdown(
        "🚨 **Urgence ?** Les numéros d'urgence varient selon les pays : demandez-les à LexPen-AI "
        "et vérifiez-les. [📞 112](tel:112) est souvent redirigé vers les secours locaux depuis un mobile."
    )

# Limites pour les fichiers joints
TYPES_ACCEPTES = [
    "pdf", "png", "jpg", "jpeg", "webp", "txt",
    "mp3", "wav", "m4a", "aac", "ogg", "flac",
    "mp4", "mov", "webm", "mpeg", "mpg",
]
TAILLE_MAX_MO = 15      # par fichier
TAILLE_TOTALE_MAX_MO = 18  # total par message (limite d'envoi à Gemini : 20 Mo)
NB_MAX_FICHIERS = 3
TYPES_MIME = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "txt": "text/plain",
    "mp3": "audio/mp3",
    "wav": "audio/wav",
    "m4a": "audio/aac",
    "aac": "audio/aac",
    "ogg": "audio/ogg",
    "flac": "audio/flac",
    "mp4": "video/mp4",
    "mov": "video/mov",
    "webm": "video/webm",
    "mpeg": "video/mpeg",
    "mpg": "video/mpg",
TYPES_GENERES = [
    "pdf", "png", "jpg", "jpeg", "webp", "txt",
    "mp3", "wav", "m4a", "aac", "ogg", "flac",
    "mp4", "mov", "webm", "mpeg", "mpg",
]}


@st.cache_resource
def client_gemini():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


MODELE = st.secrets.get("MODEL_NAME", "gemini-3.8-flash")
SECOURS = "gemini-3.5-flash-lite"
MODELES = [MODELE] if MODELE == SECOURS else [MODELE, SECOURS]
BASE_INSTRUCTIONS = st.secrets.get("SYSTEM_PROMPT", "Tu es LexPen-AI.")
MALI_INSTRUCTIONS = st.secrets.get(
    "MALI_PROMPT", "Pour cette conversation, le droit applicable est le droit malien."
)
AUTRE_INSTRUCTIONS = st.secrets.get(
    "AUTRE_PAYS_PROMPT",
    "Pour cette conversation, le droit applicable est celui du pays indiqué. "
    "Ne cite un article ou une peine que si tu en es certain.",
)
if EN_FRANCE:
    INSTRUCTIONS = BASE_INSTRUCTIONS + "\n\nDROIT APPLICABLE POUR CETTE CONVERSATION : FRANCE"
elif EN_MALI:
    INSTRUCTIONS = (
        BASE_INSTRUCTIONS
        + "\n\nDROIT APPLICABLE POUR CETTE CONVERSATION : MALI\n"
        + MALI_INSTRUCTIONS
    )
else:
    INSTRUCTIONS = (
        BASE_INSTRUCTIONS
        + f"\n\nDROIT APPLICABLE POUR CETTE CONVERSATION : {NOM_PAYS}\n"
        + AUTRE_INSTRUCTIONS
    )

FICHE_CONSIGNE = """
Rédige maintenant une FICHE DE SIGNALEMENT à partir de la conversation ci-dessous, que la personne pourra lire au téléphone ou remettre à un service compétent. Structure :
1. Résumé en 3 lignes
2. Chronologie des faits (dates, lieux ; mets [à compléter] si l'information manque)
3. Personnes ou structures impliquées (sans inventer de noms ; mets [à compléter])
4. Préjudice subi
5. Preuves disponibles et preuves à conserver
6. Qualifications possibles (au conditionnel, avec les textes de référence seulement si tu es certain)
7. Service compétent et démarche conseillée (plainte, numéro, site)
8. Questions restant à éclaircir
N'ajoute aucun fait absent de la conversation. N'inclus aucun nom, adresse ni numéro de compte. Termine par : « Fiche générée par LexPen-AI : information générale, à vérifier avec un avocat. »
"""

if "messages" not in st.session_state:
    st.session_state.messages = []
if "fiche" not in st.session_state:
    st.session_state.fiche = None


def generer_fiche():
    historique = "\n\n".join(
        ("Utilisateur : " if m["role"] == "user" else "LexPen-AI : ") + m["content"]
        for m in st.session_state.messages
    )
    for modele in MODELES:
        try:
            retour = client_gemini().models.generate_content(
                model=modele,
                contents=FICHE_CONSIGNE + "\n\nCONVERSATION :\n" + historique,
                config=types.GenerateContentConfig(system_instruction=INSTRUCTIONS),
            )
            if retour.text:
                return retour.text
        except Exception:
            continue
    return None

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if st.session_state.messages:
    if st.button("📝 Générer ma fiche de signalement"):
        with st.spinner("Rédaction de la fiche…"):
            fiche = generer_fiche()
        st.session_state.fiche = fiche or "Désolée, la fiche n'a pas pu être générée. Réessayez dans un instant."

if st.session_state.fiche:
    with st.expander("📝 Ma fiche de signalement", expanded=True):
        st.markdown(st.session_state.fiche)
        st.download_button(
            "⬇️ Télécharger la fiche (.txt)",
            st.session_state.fiche,
            file_name="fiche-signalement-lexpen-ai.txt",
        )

saisie = st.chat_input(
    "Décrivez votre situation ou posez votre question…",
    accept_file="multiple",
    file_type=TYPES_ACCEPTES,
    accept_audio=True,
)

if saisie:
    texte = (saisie.text or "").strip()
    fichiers = list(saisie.files or [])
    vocal = getattr(saisie, "audio", None)

    # Vérifications sur les fichiers joints
    erreur_fichier = None
    tous = fichiers + ([vocal] if vocal else [])
    if len(fichiers) > NB_MAX_FICHIERS:
        erreur_fichier = f"Vous pouvez joindre {NB_MAX_FICHIERS} fichiers au maximum par message."
    elif any(f.size > TAILLE_MAX_MO * 1024 * 1024 for f in tous):
        erreur_fichier = f"Chaque fichier doit faire {TAILLE_MAX_MO} Mo au maximum."
    elif sum(f.size for f in tous) > TAILLE_TOTALE_MAX_MO * 1024 * 1024:
        erreur_fichier = f"Le total des fichiers doit faire {TAILLE_TOTALE_MAX_MO} Mo au maximum."

    if erreur_fichier:
        st.warning(erreur_fichier)
    elif not texte and not tous:
        pass
    else:
        if not texte:
            if vocal and not fichiers:
                texte = "Voici mon message vocal. Écoute-le, résume-le et oriente-moi."
            else:
                texte = "Voici un fichier joint. Peux-tu l'analyser et m'orienter ?"

        noms = [f.name for f in fichiers]
        if vocal:
            noms.append("🎤 message vocal")
        affichage = texte
        if noms:
            affichage += "\n\n📎 " + ", ".join(noms)

        st.session_state.fiche = None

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
        if vocal:
            parties.append(types.Part.from_bytes(data=vocal.getvalue(), mime_type="audio/wav"))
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

import streamlit as st
from trans_fn import translate_and_speak, cleanup

def translator_ui(tab_name="Live Translator"):
    """
    Streamlit UI for the Translator module.
    Can be called inside any tab or container.
    """
    # ---------------- UI Header ----------------
    st.header(f"🎙 {tab_name}")

    # ---------------- Language Maps ----------------
    source_langs = {
        "Hindi": "hi-IN",
        "Urdu": "ur-PK",
        "Telugu": "te-IN"
    }
    target_langs = {
        "English": "en",
        "Hindi": "hi",
        "Urdu": "ur",
        "Telugu": "te"
    }

    # ---------------- Language Selection ----------------
    source_choice = st.selectbox("Select Source Language", list(source_langs.keys()), key="src_lang")
    target_choice = st.selectbox("Select Target Language", list(target_langs.keys()), key="tgt_lang")

    # Map names to codes
    source_lang = source_langs[source_choice]
    target_lang = target_langs[target_choice]

    # ---------------- Buttons ----------------
    col1, col2 = st.columns(2)

    with col1:
        if st.button("🎤 Speak", key="speak_btn"):
            st.info(f"🎧 Listening in {source_choice}...")
            original, translated = translate_and_speak(source_lang, target_lang)

            if original and translated:
                st.success(f"🗣 You said ({source_choice}): {original}")
                st.success(f"🌎 Translation ({target_choice}): {translated}")
            else:
                st.warning("⚠️ No speech detected.")

    with col2:
        if st.button("⏹ Stop", key="stop_btn"):
            cleanup()
            st.stop()

# Run UI
translator_ui()

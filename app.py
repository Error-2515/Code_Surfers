# app.py
import streamlit as st
import threading
import time
import hearing_st as hau
import trans_st as tst
# Import your two modules
import text_fn as txf

tab1,tab2,tab3=st.tabs(["Hearing Aids","Live Audio Translator","Audio to Text"])
# ---------------- Stream Control Flags ----------------
# hearing_aid_thread = None
# hearing_aid_running = False
with tab1:
    hau.hearing_aid_ui(tab_name="Hearing Aids")

with tab2:
    tst.translator_ui()

with tab3:
    transcribe_thread = None
    transcribe_running = False

    # Shared transcription results
    transcriptions = []


 
    # ---------------- Transcription Function ----------------
    def run_transcription():
        global transcribe_running
        transcribe_running = True

        # Override txf.save_and_transcribe to capture results
        def save_and_transcribe(frames):
            text = txf.model.transcribe(txf._save_temp_wav(frames))["text"]
            if text.strip():
                transcriptions.append(text.strip())

        # Monkey-patch with our custom version
        txf.save_and_transcribe = save_and_transcribe

        try:
            txf.init_model("tiny")
            txf.record_and_process(transcribe=True)
        except Exception as e:
            st.error(f"Error in transcription: {e}")
        finally:
            transcribe_running = False


    # ---------------- Utility: Patch txf to save temp wav without print ----------------
    import tempfile, wave, os
    def _save_temp_wav(frames):
        """Utility to write frames to a temp wav and return its path."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmpfile:
            tmp_path = tmpfile.name
        with wave.open(tmp_path, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(txf.RATE)
            wf.writeframes(b''.join(frames))
        return tmp_path
    txf._save_temp_wav = _save_temp_wav



    st.header("🎙 Live Transcription")

    col1, col2 = st.columns([1, 1])
    with col1:
        if not transcribe_running:
            if st.button("📝 Start Transcription"):
                transcriptions.clear()  # reset old ones
                transcribe_thread = threading.Thread(target=run_transcription, daemon=True)
                transcribe_thread.start()


    with col2:
        if st.button("⏹ stop Transcript"):
            transcriptions.clear()

    # Display transcription results in scrollable box
    transcript_box = st.empty()

    def render_transcriptions():
        """Render all collected transcriptions in a scrollable div."""
        full_text = "\n".join(transcriptions)
        transcript_box.markdown(
            f"""
            <div style="height:300px; overflow-y:scroll; border:1px solid #ccc; 
                        padding:10px; border-radius:5px; background-color:#f9f9f9; 
                        font-family:monospace; white-space:pre-wrap;color:#000000;">
                {full_text}
            </div>
            """,
            unsafe_allow_html=True
        )

    # Keep updating while transcription is running
    while transcribe_running:
        render_transcriptions()
        time.sleep(1)

    # Always render whatever is collected
    render_transcriptions()

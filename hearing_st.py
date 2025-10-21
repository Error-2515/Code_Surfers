import streamlit as st
import threading
import hearing_fn

def hearing_aid_ui(tab_name="Hearing Aid"):
    """
    Streamlit UI for the Hearing Aid module.
    Can be called inside any tab or container.
    """
    # ---------------- Session State ----------------
    if "hearing_thread" not in st.session_state:
        st.session_state.hearing_thread = None
    if "hearing_stop_event" not in st.session_state:
        st.session_state.hearing_stop_event = None
    if "hearing_running" not in st.session_state:
        st.session_state.hearing_running = False

    # ---------------- UI Header ----------------
    st.header(f"🎧 {tab_name}")

    # ---------------- Settings ----------------
    st.sidebar.header("⚙️ Settings")
    fs = st.sidebar.number_input("Sample Rate", value=48000, step=1000,key="fh_{tab_name}")
    blocksize = st.sidebar.number_input("Block Size", value=4096, step=512,key="bs_{tab_name}")
    low = st.sidebar.number_input("Low Cutoff (Hz)", value=400,key="l_{tab_name}")
    high = st.sidebar.number_input("High Cutoff (Hz)", value=4000,key="h_{tab_name}")
    calibrate = st.sidebar.checkbox("Calibrate Noise", value=False)
    agc = st.sidebar.checkbox("Enable AGC", value=True)
    ng = st.sidebar.checkbox("Enable Noise Gate", value=True)

    # ---------------- Start/Stop Functions ----------------
    def start_hearing_aid():
        if st.session_state.hearing_running:
            return  # already running
        st.session_state.hearing_stop_event = threading.Event()
        st.session_state.hearing_thread = threading.Thread(
            target=hearing_fn.start_stream,
            kwargs={
                "fs": fs,
                "blocksize": blocksize,
                "low": low,
                "high": high,
                "calibrate": calibrate,
                "agc": agc,
                "noise_gate_enabled": ng,
                "stop_event": st.session_state.hearing_stop_event
            },
            daemon=True
        )
        st.session_state.hearing_thread.start()
        st.session_state.hearing_running = True

    def stop_hearing_aid():
        if st.session_state.hearing_stop_event:
            st.session_state.hearing_stop_event.set()
        st.session_state.hearing_running = False

    # ---------------- Start/Stop Buttons ----------------
    col1, col2 = st.columns(2)

    with col1:
        st.button(
            "▶️ Start Hearing Aid",
            on_click=start_hearing_aid,
            disabled=st.session_state.hearing_running
        )

    with col2:
        st.button(
            "⏹ Stop Hearing Aid",
            on_click=stop_hearing_aid,
            disabled=not st.session_state.hearing_running
        )

    # ---------------- Status Display ----------------
    if st.session_state.hearing_running:
        st.info("Hearing aid running...")
    else:
        st.success("Hearing aid stopped.")
__name__=="__main__"
hearing_aid_ui()
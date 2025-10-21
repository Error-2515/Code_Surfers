# hearing_aid.py
import pyaudio
import numpy as np
import whisper
import queue
import tempfile
import wave
import os
import time

# ------------------ Config ------------------
RATE = 16000          # sample rate
CHUNK = 1024          # buffer size
DEVICE_INDEX = None   # set mic device index if needed
AMPLIFY_FACTOR = 2.0  # amplify others' voices
SELF_VOICE_THRESHOLD = 0.6  # adjust to filter your own voice

# ------------------ Globals ------------------
audio_queue = queue.Queue()
model = None  # Whisper model placeholder


# ------------------ Init Model ------------------
def init_model(size="base"):
    """Load Whisper model once."""
    global model
    print(f"Loading Whisper model... ({size})")
    model = whisper.load_model(size)
    print("model loaded")
    return model


# ------------------ Audio Callback ------------------
def audio_callback(in_data, frame_count, time_info, status):
    audio_queue.put(in_data)
    return (in_data, pyaudio.paContinue)


# ------------------ Record + Process ------------------
def record_and_process(transcribe=True):
    """Capture mic input, suppress own voice, amplify others, optionally transcribe."""
    if model is None and transcribe:
        raise RuntimeError("Whisper model not initialized. Call init_model() first.")

    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paInt16,
                    channels=1,
                    rate=RATE,
                    input=True,
                    frames_per_buffer=CHUNK,
                    stream_callback=audio_callback)

    stream.start_stream()
    print("🎤 Listening... Press Ctrl+C to stop.")

    frames = []
    try:
        while True:
            if not audio_queue.empty():
                data = audio_queue.get()
                audio_np = np.frombuffer(data, dtype=np.int16).astype(np.float32)

                # --- Normalize audio ---
                audio_np = audio_np / 32768.0

                # --- Self voice suppression ---
                energy = np.mean(np.abs(audio_np))
                if energy > SELF_VOICE_THRESHOLD:
                    audio_np *= 0.2  # suppress if too loud (likely your own voice)
                else:
                    audio_np *= AMPLIFY_FACTOR

                # --- Store to frames for transcription ---
                frames.append((audio_np * 32768).astype(np.int16).tobytes())

                # Every ~5 seconds, transcribe
                if transcribe and len(frames) > int(RATE / CHUNK * 5):
                    save_and_transcribe(frames)
                    frames = []

    except KeyboardInterrupt:
        print("Stopping...")
        stream.stop_stream()
        stream.close()
        p.terminate()

def _save_temp_wav(frames):
    import tempfile, wave
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmpfile:
        tmp_path = tmpfile.name
    with wave.open(tmp_path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(b''.join(frames))
    return tmp_path

# ------------------ Save + Transcribe ------------------
def save_and_transcribe(frames):
    """Save buffer to WAV and transcribe with Whisper (safe cleanup)."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmpfile:
        tmp_path = tmpfile.name

    # Write WAV safely (auto-close with context manager)
    with wave.open(tmp_path, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(b''.join(frames))

    # Run Whisper transcription
    result = model.transcribe(tmp_path)
    print("📝 Transcription:", result["text"])

    # Cleanup with retry in case Windows holds the lock
    try:
        os.remove(tmp_path)
    except PermissionError:
        time.sleep(0.5)
        try:
            os.remove(tmp_path)
        except Exception as e:
            print(f"⚠️ Could not delete temp file: {e}")


# ------------------ Example Run ------------------
if __name__ == "__main__":
    init_model("tiny")     # load whisper model
    record_and_process()   # start live processing

import os
import pygame
import speech_recognition as sr
from googletrans import Translator
from gtts import gTTS

# ------------------ Init ------------------
if not pygame.mixer.get_init():   # ✅ init only if not already initialized
    pygame.mixer.init()

TEMP_FILES = ["temp_a.mp3", "temp_b.mp3"]
file_index = 0
tts_cache = {}

# ------------------ TTS ------------------
def speak_text(text: str, lang: str = "en"):
    """Convert text to speech and play it using pygame mixer."""
    global file_index

    if not pygame.mixer.get_init():  # ✅ Re-init mixer if it was quit
        pygame.mixer.init()

    try:
        filename = TEMP_FILES[file_index]
        file_index = (file_index + 1) % 2

        if text in tts_cache:
            filename = tts_cache[text]
        else:
            if os.path.exists(filename):
                try:
                    os.remove(filename)
                except PermissionError:
                    print(f"⚠️ Could not delete {filename}, skipping overwrite.")

            # gTTS supports Telugu with "te"
            tts = gTTS(text=text, lang=lang, slow=False)
            tts.save(filename)
            tts_cache[text] = filename

        pygame.mixer.music.load(filename)
        pygame.mixer.music.play()

    except Exception as e:
        print(f"🔇 Could not speak translation: {e}")

# ------------------ STT ------------------
def recognize_speech(source_lang: str = "hi-IN") -> str:
    """Capture speech from microphone and return recognized text."""
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.8)
        try:
            audio = recognizer.listen(source, timeout=3, phrase_time_limit=5)
            text = recognizer.recognize_google(audio, language=source_lang)
            return text
        except sr.WaitTimeoutError:
            return None
        except sr.UnknownValueError:
            return None
        except sr.RequestError:
            raise RuntimeError("Speech Recognition service unavailable.")

# ------------------ Translation ------------------
def translate_text(text: str, target_lang: str = "en") -> str:
    """Translate text using Google Translate."""
    translator = Translator()
    translated = translator.translate(text, dest=target_lang)
    return translated.text

# ------------------ High-level function ------------------
def translate_and_speak(source_lang: str = "hi-IN", target_lang: str = "en"):
    """
    Listen in `source_lang`, translate to `target_lang`,
    return recognized + translated text, and play TTS.
    """
    text = recognize_speech(source_lang)
    if not text:
        return None, None

    translated = translate_text(text, target_lang)

    # gTTS requires 2-letter code for target language
    speak_text(translated, lang=target_lang.split("-")[0])
    return text, translated

# ------------------ Cleanup ------------------
def cleanup():
    """Stop pygame mixer when done."""
    pygame.mixer.quit()

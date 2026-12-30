''' 
source .venv/bin/activate
'''

import streamlit as st
from faster_whisper import WhisperModel
import pandas as pd
import os
import re
from datetime import datetime
 
# ---------- PAGE SETUP (must be the first Streamlit command) ----------
st.set_page_config(page_title="Speech Pace & Filler Word Tracker", page_icon="🎤")

CSV_FILE = "progress_history.csv"
 
FILLER_WORDS = [
    "um", "umm", "uh", "uhh", "uhm", "hmm", "erm",
    "like", "you know", "so", "actually", "basically", "literally", "i mean",
]
 
# A hint for Whisper: sample text that contains fillers, so it is more likely to keep them
FILLER_PROMPT = "Umm, so, uh, I was, like, thinking... you know, hmm, let me start."


# ---------- LOAD WHISPER MODEL (cached so it only loads once) ----------
@st.cache_resource
def load_model():
    return WhisperModel("base", device="cpu", compute_type="int8")
 
model = load_model()

# ---------- HELPER FUNCTIONS ----------
def transcribe_audio(audio_path):
    segments, info = model.transcribe(audio_path, initial_prompt=FILLER_PROMPT)
    full_text = ""
    duration = 0
    for segment in segments:
        full_text += segment.text + " "
        duration = segment.end  # last segment's end time = total duration
    text = full_text.strip()
 
    # On silence, Whisper can repeat our hint back. Treat that as "no speech".
    letters_only = re.sub(r"[^a-z ]", "", text.lower())
    hint_letters = re.sub(r"[^a-z ]", "", FILLER_PROMPT.lower())
    if letters_only == hint_letters:
        text = ""
 
    return text, duration


def count_filler_words(text):
    text_lower = text.lower()
    counts = {}
    total = 0
    for filler in FILLER_WORDS:
        # word-boundary match so "like" doesn't match inside "likely"
        pattern = r"\b" + re.escape(filler) + r"\b"
        matches = re.findall(pattern, text_lower)
        if matches:
            counts[filler] = len(matches)
            total += len(matches)
    return counts, total


def calculate_wpm(text, duration_seconds):
    word_count = len(text.split())
    if duration_seconds <= 0:
        return 0, word_count
    minutes = duration_seconds / 60
    wpm = word_count / minutes
    return round(wpm, 1), word_count

def save_session(date, wpm, filler_total, word_count, duration):
    row = {
        "date": date,
        "wpm": wpm,
        "filler_count": filler_total,
        "word_count": word_count,
        "duration_sec": round(duration, 1),
    }
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    else:
        df = pd.DataFrame([row])
    df.to_csv(CSV_FILE, index=False)
    return df

 
# ---------- PAGE SETUP (must be the first Streamlit command) ----------
st.set_page_config(page_title="Speech Pace & Filler Word Tracker", page_icon="🎤")
 
# ---------- STREAMLIT APP ----------
st.title("🎤 Speech Pace & Filler Word Tracker")
st.write("Upload a recording of your practice speech to get instant feedback on your pace and filler word usage.")
 
uploaded_file = st.file_uploader("Upload an audio file", type=["mp3", "wav", "m4a"])
 
if uploaded_file is not None:
    st.success("File uploaded successfully!")
 
    # Save the uploaded file temporarily so Whisper can read it later
    temp_path = "temp_audio." + uploaded_file.name.split(".")[-1]
    with open(temp_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
 
    st.audio(temp_path)
 
    if st.button("Analyze Speech"):
        with st.spinner("Transcribing your speech... this may take a moment."):
            text, duration = transcribe_audio(temp_path)
 
        st.subheader("📝 Transcript")
        st.write(text)

              # Calculate metrics
        wpm, word_count = calculate_wpm(text, duration)
        filler_counts, filler_total = count_filler_words(text)
 
        # Display metrics
        st.subheader("📊 Results")
        col1, col2, col3 = st.columns(3)
        col1.metric("Speaking Pace", f"{wpm} WPM")
        col2.metric("Filler Words", filler_total)
        col3.metric("Duration", f"{round(duration, 1)}s")

                # Pace feedback
        if wpm < 110:
            st.info("Your pace is a bit slow. Aim for 110-160 WPM for a natural conversational speed.")
        elif wpm > 160:
            st.warning("You're speaking quite fast. Try slowing down slightly for clarity.")
        else:
            st.success("Great pace! You're in the ideal range for clear, engaging speech.")

                # Filler word breakdown
        if filler_counts:
            st.subheader("🔍 Filler Word Breakdown")
            filler_df = pd.DataFrame(list(filler_counts.items()), columns=["Filler Word", "Count"])
            st.bar_chart(filler_df.set_index("Filler Word"))
        else:
            st.success("No filler words detected! 🎉")

        # Save to history
        today = datetime.now().strftime("%Y-%m-%d %H:%M")
        save_session(today, wpm, filler_total, word_count, duration)
 
        st.balloons()


        # Clean up temp file
        os.remove(temp_path)


# ---------- PROGRESS HISTORY ----------
st.divider()
st.subheader("📈 Progress Over Time")
 
if os.path.exists(CSV_FILE):
    history_df = pd.read_csv(CSV_FILE)
    if len(history_df) > 0:
        history_df = history_df.set_index("date")
        st.write("Speaking pace (words per minute)")
        st.bar_chart(history_df["wpm"])
        st.write("Filler words per session")
        st.bar_chart(history_df["filler_count"])
        st.dataframe(history_df)
    else:
        st.write("No sessions recorded yet. Analyze a speech above to get started!")
else:
    st.write("No sessions recorded yet. Analyze a speech above to get started!")

 
        # (the metrics come in the next step)


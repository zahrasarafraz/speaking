''' 
source .venv/bin/activate
'''

import streamlit as st
from faster_whisper import WhisperModel
import os

# Configure Streamlit page layout
st.set_page_config(
    page_title="Private Speaking",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ---------- LOAD WHISPER MODEL (cached so it only loads once) ----------
@st.cache_resource
def load_model():
    return WhisperModel("base", device="cpu", compute_type="int8")
 
model = load_model()

# ---------- HELPER FUNCTIONS ----------
def transcribe_audio(audio_path):
    segments, info = model.transcribe(audio_path)
    full_text = ""
    duration = 0
    for segment in segments:
        full_text += segment.text + " "
        duration = segment.end  # last segment's end time = total duration
    return full_text.strip(), duration

def calculate_wpm(text, duration_seconds):
    word_count = len(text.split())
    if duration_seconds <= 0:
        return 0, word_count
    minutes = duration_seconds / 60
    wpm = word_count / minutes
    return round(wpm, 1), word_count

# ---------- FILLER WORD DETECTION (uses the Whisper transcript) ----------
FILLER_WORDS = ["um", "umm", "uh", "uhh", "uhm", "er", "ah", "hmm", "like"]

def detect_filler_words(text):
    words = [w.strip(".,!?;:\"'").lower() for w in text.split()]
    counts = {}
    for filler in FILLER_WORDS:
        n = words.count(filler)
        if n > 0:
            counts[filler] = n
    return counts

# Initialize state for uploaded audio
if "uploaded_audio" not in st.session_state:
    st.session_state.uploaded_audio = None

# Custom CSS styling to match reference visuals
st.markdown("""
<style>
    /* Hide Streamlit Chrome */
    #MainMenu, footer, header { visibility: hidden; }
    
    .stApp {
        background-color: #9482ff !important;
        color: white;
    }
    
    @import url('https://fonts.googleapis.com/css2?family=Fredoka:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    /* Fixed Top-Left Logo */
    .brand-logo {
        position: fixed;
        top: 24px;
        left: 32px;
        z-index: 999;
        display: flex;
        align-items: center;
        gap: 8px;
        font-family: 'Fredoka', sans-serif;
        font-size: 20px;
        font-weight: 700;
        color: white;
    }

    /* Decorative Background Circles & Angled Lines */
    .bg-circle {
        position: fixed;
        border-radius: 50%;
        background: rgba(255, 255, 255, 0.16);
        pointer-events: none;
        z-index: 0;
    }
    .bg-c1 { width: 200px; height: 200px; top: -30px; left: 15px; }
    .bg-c1::after {
        content: ''; position: absolute; width: 130px; height: 2px;
        background: rgba(255, 255, 255, 0.45); top: 60px; left: 20px; transform: rotate(-10deg);
    }
    .bg-c2 { width: 160px; height: 160px; top: 40px; right: 70px; }
    .bg-c2::after {
        content: ''; position: absolute; width: 110px; height: 2px;
        background: rgba(255, 255, 255, 0.45); top: 70px; left: 15px; transform: rotate(40deg);
    }
    .bg-c3 { width: 260px; height: 260px; bottom: -50px; left: 10px; }
    .bg-c3::after {
        content: ''; position: absolute; width: 170px; height: 2px;
        background: rgba(255, 255, 255, 0.45); top: 130px; left: 30px; transform: rotate(-18deg);
    }
    .bg-c4 { width: 190px; height: 190px; bottom: 20px; right: 30px; }
    .bg-c4::after {
        content: ''; position: absolute; width: 120px; height: 2px;
        background: rgba(255, 255, 255, 0.45); top: 60px; left: 10px; transform: rotate(-38deg);
    }

    /* Section Containers */
    .hero-container {
        min-height: 90vh;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
        position: relative;
        z-index: 2;
    }

    /* Tilted Headline Typography */
    .title-stacked {
        font-family: 'Fredoka', sans-serif;
        font-size: 64px;
        font-weight: 700;
        line-height: 1.15;
        color: white;
        margin-bottom: 24px;
    }
    .tilt-1 { transform: rotate(-3deg); display: block; }
    .tilt-2 { transform: rotate(2deg); display: block; }
    .tilt-3 { transform: rotate(-1deg); display: block; }
    .tilt-4 { transform: rotate(-3.5deg); display: block; }

    .sub-text {
        font-size: 16px;
        color: rgba(255, 255, 255, 0.95);
        max-width: 560px;
        margin-top: 20px;
        line-height: 1.5;
    }

    /* Custom Button Styling */
    div.stButton > button {
        background-color: #55a8ff !important;
        color: white !important;
        border: none !important;
        border-radius: 25px !important;
        padding: 10px 32px !important;
        font-size: 14px !important;
        font-weight: 700 !important;
        letter-spacing: 0.5px !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.12) !important;
    }
    div.stButton > button:hover {
        background-color: #3b97f5 !important;
    }

    /* Upload Circle Frame */
    .upload-circle {
        width: 150px;
        height: 150px;
        background: white;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        margin: 0 auto 20px auto;
        box-shadow: 0 8px 20px rgba(0,0,0,0.08);
    }

    /* Page 3 Feedback Cards */
    .feedback-box {
        background-color: white;
        color: #2b2b2b;
        border-radius: 14px;
        padding: 18px 22px;
        margin-bottom: 16px;
        font-size: 14px;
        line-height: 1.45;
        box-shadow: 0 6px 18px rgba(0,0,0,0.06);
    }
    
    .review-heading {
        font-family: 'Fredoka', sans-serif;
        font-size: 44px;
        font-weight: 700;
        line-height: 1.25;
        color: white;
        transform: rotate(-2deg);
        margin-bottom: 24px;
    }

    /* Streamlit Audio Player Wrapper */
    .audio-card {
        background-color: #17112d;
        border: 2px dashed #0099ff;
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

# Fixed Header Brand Logo
st.markdown("""
<div class="brand-logo">
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
        <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z"></path>
        <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
        <line x1="12" y1="19" x2="12" y2="22"></line>
    </svg>
    Private Speaking
</div>

<div class="bg-circle bg-c1"></div>
<div class="bg-circle bg-c2"></div>
<div class="bg-circle bg-c3"></div>
<div class="bg-circle bg-c4"></div>
""", unsafe_allow_html=True)

# Render View Logic
if st.session_state.uploaded_audio is None:
    # -------------------------------------------------------------------------
    # PAGE 1: Landing View
    # -------------------------------------------------------------------------
    st.markdown("""
    <div class="hero-container" id="page-1">
        <div class="title-stacked">
            <span class="tilt-1">Master</span>
            <span class="tilt-2">your</span>
            <span class="tilt-3">next</span>
            <span class="tilt-4">presentation</span>
        </div>
    """, unsafe_allow_html=True)

    # Scroll Trigger Button
    col_l, col_m, col_r = st.columns([1, 1, 1])
    with col_m:
        if st.button("GET STARTED", key="get_started"):
            st.markdown("""
            <script>
                var page2 = window.parent.document.getElementById("page-2");
                if (page2) { page2.scrollIntoView({ behavior: 'smooth' }); }
            </script>
            """, unsafe_allow_html=True)

    st.markdown("""
        <div class="sub-text">
            Present your ideas effectively with confidential test-runs, detailed feedback, and personalized improvement plans.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # -------------------------------------------------------------------------
    # PAGE 2: Upload View (Scrollable below Page 1)
    # -------------------------------------------------------------------------
    st.markdown("""
    <div class="hero-container" id="page-2">
        <div class="upload-circle">
            <svg width="42" height="42" viewBox="0 0 24 24" fill="none" stroke="#9482ff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                <polyline points="17 8 12 3 7 8"></polyline>
                <line x1="12" y1="3" x2="12" y2="15"></line>
            </svg>
        </div>
        <div style="font-family: 'Fredoka', sans-serif; font-size: 34px; font-weight: 700; margin-bottom: 20px;">
            Upload your first test-run!
        </div>
    """, unsafe_allow_html=True)

    # Audio file upload input (only accepts audio, rejecting video)
    audio_file = st.file_uploader(
        "Upload audio file",
        type=["mp3", "wav", "m4a", "ogg", "aac"],
        label_visibility="collapsed"
    )

    # Or record directly in the browser (Streamlit >= 1.40)
    st.markdown(
        '<div style="font-family: \'Fredoka\', sans-serif; font-size: 22px; font-weight: 700; margin: 20px 0 10px 0;">'
        'or record one now</div>',
        unsafe_allow_html=True
    )
    recorded_audio = st.audio_input("Record audio", label_visibility="collapsed")

    if audio_file is not None:
        st.session_state.uploaded_audio = audio_file
        st.rerun()
    elif recorded_audio is not None:
        st.session_state.uploaded_audio = recorded_audio
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

else:
    # -------------------------------------------------------------------------
    # PAGE 3: Review View (Displayed after file upload)
    # -------------------------------------------------------------------------
    st.markdown('<div style="padding-top: 90px; padding-bottom: 50px;">', unsafe_allow_html=True)
    
    left_col, right_col = st.columns([1, 1], gap="large")

    with left_col:
        st.markdown("""
        <div class="review-heading">
            Excellent first run! Now let's review.
        </div>
        """, unsafe_allow_html=True)

        # Audio visual container holding the native Streamlit audio player
        st.markdown('<div class="audio-card">', unsafe_allow_html=True)
        st.audio(st.session_state.uploaded_audio, format="audio/mp3")
        st.markdown('</div>', unsafe_allow_html=True)

        # Save the uploaded file temporarily so Whisper can read it later
        uploaded_file = st.session_state.uploaded_audio
        # Recordings come in as WAV and may not have an extension in their name
        ext = os.path.splitext(uploaded_file.name)[1].lstrip(".") or "wav"
        temp_path = "temp_audio." + ext
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        if st.button("Analyze Speech"):
            with st.spinner("Transcribing your speech... this may take a moment."):
                text, duration = transcribe_audio(temp_path)

            st.subheader("📝 Transcript")
            st.write(text)

            # Calculate pace
            wpm, word_count = calculate_wpm(text, duration)

            # Display metrics
            st.subheader("📊 Results")
            col1, col2, col3 = st.columns(3)
            col1.metric("Speaking Pace", f"{wpm} WPM")
            col2.metric("Word Count", word_count)
            col3.metric("Duration", f"{round(duration, 1)}s")

            # Filler words
            filler_counts = detect_filler_words(text)
            st.subheader("🗣️ Filler Words")
            st.metric("Total Filler Words", sum(filler_counts.values()))
            if filler_counts:
                for filler, n in filler_counts.items():
                    st.write(f"• \"{filler}\": {n}")
            else:
                st.write("No filler words detected.")

            # Clean up temp file
            os.remove(temp_path)

        if st.button("← Upload another recording", key="reset"):
            st.session_state.uploaded_audio = None
            st.rerun()

    with right_col:
        st.markdown("""
        <div style="margin-top: 10px;">
            <div class="feedback-box">
                • In the beginning, try to set a pace where later less memorized areas don't sound very slow
            </div>
            <div class="feedback-box">
                • Project more overall in your presentation
            </div>
            <div class="feedback-box">
                • You seem to have trouble recalling sections of your speech that involves a lot of numeric evidence. Try writing down only the numbers in your speech down in the order they are in again and again to build memory.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)
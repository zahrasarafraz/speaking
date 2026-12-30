import streamlit as st
from faster_whisper import WhisperModel
import os
 
# ---------- PAGE SETUP (must be the first Streamlit command) ----------
st.set_page_config(page_title="Speech Pace & Filler Word Tracker", page_icon="🎤")
 
# ---------- LOAD WHISPER MODEL (cached so it only loads once) ----------
@st.cache_resource
def load_model():
    return WhisperModel("base", device="cpu", compute_type="int8")
 
model = load_model()

 
model = WhisperModel("base", device="cpu", compute_type="int8") 
 
segments, info = model.transcribe("testhello.m4a") 
 
print("Detected language:", info.language) 
for segment in segments: 
    print(f"[{segment.start:.2f}s -> {segment.end:.2f}s] {segment.text}")

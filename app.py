import base64
import os
import re

import streamlit as st
from PyPDF2 import PdfReader
import requests
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="AI Study Assistant", page_icon="📚")
st.title("📚 AI Study Assistant")
st.write("Upload a PDF, ask questions, and generate a quiz from it.")

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');
    .stApp, [data-testid='stAppViewContainer'] { background: linear-gradient(180deg, #1b2a4a 0%, #16233f 55%, #101a30 100%);
             font-family: 'VT323', monospace; }
    .stApp, .stApp p, .stApp label, .stApp li { font-size: 1.25rem; color: #cfe3ff; }
    h1, h1 span { font-family: 'Press Start 2P', monospace !important; font-size: 1.6rem !important;
         color: #7dd3fc !important; text-shadow: 4px 4px 0 #0b1220; line-height: 1.6 !important; }
    .stButton > button { background: #22365e; color: #a5f3fc; border: 3px solid #7dd3fc;
        border-radius: 0; box-shadow: 5px 5px 0 #0b1220; font-family: 'VT323', monospace;
        font-size: 1.3rem; padding: 0.35rem 1.2rem; }
    .stButton > button:hover { background: #2b4474; color: #ffffff;
        transform: translate(2px, 2px); box-shadow: 3px 3px 0 #0b1220; }
    section[data-testid="stSidebar"] { background: #101a30; border-right: 3px solid #22365e; }
    div[data-testid="stFileUploader"] { background: rgba(125,211,252,0.07);
        border: 3px dashed #3b5b8c; border-radius: 0; padding: 8px; }
    .stTextInput input { background: #0f1c33; color: #cfe3ff; border: 3px solid #3b5b8c;
        border-radius: 0; font-family: 'VT323', monospace; font-size: 1.25rem; }
    div[data-testid="stAlert"] { border-radius: 0; border: 3px solid #3b5b8c; }
    [data-testid='stHeader'] { background: transparent; }
    </style>
    """,
    unsafe_allow_html=True,
)


# Pixel-art background image (falls back to plain blue if missing)
_bg_css = ""
try:
    with open(os.path.join(os.path.dirname(__file__), "background.jpg"), "rb") as _f:
        _b64 = base64.b64encode(_f.read()).decode()
    _bg_css = f"""
    .stApp, [data-testid='stAppViewContainer'] {{
        background: linear-gradient(rgba(10,18,36,0.72), rgba(10,18,36,0.85)),
                    url("data:image/jpeg;base64,{_b64}") center / cover fixed no-repeat !important;
    }}
    """
except Exception:
    pass
if _bg_css:
    st.markdown(f"<style>{_bg_css}</style>", unsafe_allow_html=True)


api_key = os.getenv("GEMINI_API_KEY") or st.sidebar.text_input(
    "Gemini API Key", type="password"
)
if not api_key:
    st.warning("Add your GEMINI_API_KEY in a .env file or paste it in the sidebar.")
    st.stop()

def ask_gemini(prompt):
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"
    response = requests.post(
        url,
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]


def read_pdf(uploaded_file):
    reader = PdfReader(uploaded_file)
    text = ""
    for page in reader.pages:
        text += (page.extract_text() or "") + "\n"
    return text


def make_chunks(text, size=900):
    words = text.split()
    return [" ".join(words[i : i + size]) for i in range(0, len(words), size)]


def find_relevant_chunks(chunks, question, top_k=3):
    q_words = set(re.findall(r"\w+", question.lower()))
    scored = []
    for chunk in chunks:
        c_words = set(re.findall(r"\w+", chunk.lower()))
        scored.append((len(q_words & c_words), chunk))
    scored.sort(reverse=True, key=lambda x: x[0])
    return [chunk for score, chunk in scored[:top_k] if score > 0] or chunks[:top_k]


uploaded = st.file_uploader("Upload your study PDF", type=["pdf"])

if uploaded:
    text = read_pdf(uploaded)
    if not text.strip():
        st.error("No text found in this PDF. Try a text PDF, not a scanned image PDF.")
        st.stop()

    chunks = make_chunks(text)
    st.success(f"PDF loaded: {len(text.split())} words, {len(chunks)} chunks.")

    question = st.text_input("Ask a question from this PDF")
    if st.button("Get Answer") and question:
        context = "\n\n".join(find_relevant_chunks(chunks, question))
        prompt = f"""Answer only from the context below.
If the answer is not in the context, say: Not found in the PDF.

Context:
{context}

Question: {question}
Answer in simple English with bullet points."""
        with st.spinner("Thinking..."):
            st.write(ask_gemini(prompt))

    if st.button("Generate 5-Question Quiz"):
        context = "\n\n".join(chunks[:3])
        prompt = f"""Make 5 MCQs from this study material.
Give 4 options for each and write the correct answer at the end.

Material:
{context}"""
        with st.spinner("Making quiz..."):
            st.write(ask_gemini(prompt))

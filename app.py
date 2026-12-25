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
    .stApp { background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 55%, #312e81 100%); }
    h1 { background: linear-gradient(90deg, #38bdf8, #a78bfa, #f472b6);
         -webkit-background-clip: text; -webkit-text-fill-color: transparent;
         font-size: 2.6rem !important; }
    .stButton > button { background: linear-gradient(90deg, #6366f1, #ec4899);
        color: white; border: none; border-radius: 12px; padding: 0.6rem 1.4rem;
        font-weight: 600; transition: transform .15s ease; }
    .stButton > button:hover { transform: scale(1.04); color: white; }
    section[data-testid="stSidebar"] { background: rgba(15, 23, 42, 0.85); }
    div[data-testid="stFileUploader"] { background: rgba(255,255,255,0.06);
        border: 1px dashed rgba(167,139,250,0.6); border-radius: 16px; padding: 8px; }
    .stTextInput input { border-radius: 12px; }
    </style>
    """,
    unsafe_allow_html=True,
)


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

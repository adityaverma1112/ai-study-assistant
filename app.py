import os
import re

import streamlit as st
from PyPDF2 import PdfReader
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="AI Study Assistant", page_icon="📚")
st.title("📚 AI Study Assistant")
st.write("Upload a PDF, ask questions, and generate a quiz from it.")

api_key = os.getenv("GEMINI_API_KEY") or st.sidebar.text_input(
    "Gemini API Key", type="password"
)
if not api_key:
    st.warning("Add your GEMINI_API_KEY in a .env file or paste it in the sidebar.")
    st.stop()

genai.configure(api_key=api_key)
model = genai.GenerativeModel("gemini-1.5-flash")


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
            st.write(model.generate_content(prompt).text)

    if st.button("Generate 5-Question Quiz"):
        context = "\n\n".join(chunks[:3])
        prompt = f"""Make 5 MCQs from this study material.
Give 4 options for each and write the correct answer at the end.

Material:
{context}"""
        with st.spinner("Making quiz..."):
            st.write(model.generate_content(prompt).text)

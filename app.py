import os
import io

import streamlit as st
from groq import Groq
from pypdf import PdfReader
from docx import Document

# ---------------------------------------------------------------
# Page config
# ---------------------------------------------------------------
st.set_page_config(
    page_title="AI Resume Assistant",
    page_icon="📄",
    layout="wide",
)

# ---------------------------------------------------------------
# Custom CSS (makes the UI look modern)
# ---------------------------------------------------------------
st.markdown(
    """
    <style>
    .hero {
        background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
        padding: 2rem 2.5rem;
        border-radius: 18px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 24px rgba(37, 117, 252, 0.25);
    }
    .hero h1 { margin: 0; font-size: 2.4rem; }
    .hero p  { margin: .4rem 0 0 0; font-size: 1.05rem; opacity: .92; }
    .card {
        background: rgba(128,128,128,0.08);
        border: 1px solid rgba(128,128,128,0.2);
        border-radius: 14px;
        padding: 1.2rem 1.4rem;
        margin-bottom: 1rem;
    }
    div.stButton > button {
        background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: .6rem 1.4rem;
        font-weight: 600;
        transition: transform .15s ease, box-shadow .15s ease;
    }
    div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(37, 117, 252, 0.35);
        color: white;
    }
    .stTabs [data-baseweb="tab"] { font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
        <h1>📄 AI Resume Assistant</h1>
        <p>Analyze, improve and tailor your resume in seconds — powered by Groq.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------
MODELS = {
    "Llama 3.3 70B (best quality)": "llama-3.3-70b-versatile",
    "Llama 3.1 8B (fastest)": "llama-3.1-8b-instant",
}


def get_api_key(user_input: str) -> str:
    """Priority: sidebar input > Streamlit secrets > environment variable."""
    if user_input:
        return user_input
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY", "")


def extract_text(uploaded_file) -> str:
    name = uploaded_file.name.lower()
    data = uploaded_file.read()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs)
    return data.decode("utf-8", errors="ignore")


def ask_groq(api_key: str, model: str, system: str, user: str, temperature: float = 0.4) -> str:
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return response.choices[0].message.content


SYSTEM_PROMPT = (
    "You are an expert career coach, professional resume writer and ATS specialist. "
    "Give clear, honest, practical, well-formatted (Markdown) answers. "
    "Never invent experience, employers, degrees or skills that are not in the resume."
)

# ---------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")
    key_input = st.text_input(
        "Groq API Key",
        type="password",
        help="Get a free key at console.groq.com. Not needed if set in Streamlit secrets.",
    )
    model_label = st.selectbox("Model", list(MODELS.keys()))
    model = MODELS[model_label]
    temperature = st.slider("Creativity", 0.0, 1.0, 0.4, 0.1)
    st.markdown("---")
    st.caption("Built with Streamlit + Groq ⚡")

api_key = get_api_key(key_input)

# ---------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("1️⃣ Your Resume")
    uploaded = st.file_uploader("Upload PDF, DOCX or TXT", type=["pdf", "docx", "txt"])
    pasted = st.text_area("...or paste your resume text", height=180)

with col2:
    st.subheader("2️⃣ Job Description (optional)")
    job_desc = st.text_area(
        "Paste the job posting you are targeting",
        height=290,
        placeholder="Paste the job description here to get a tailored analysis...",
    )

resume_text = ""
if uploaded is not None:
    resume_text = extract_text(uploaded)
elif pasted.strip():
    resume_text = pasted.strip()

if resume_text:
    with st.expander("👀 Preview extracted resume text"):
        st.text(resume_text[:4000] + ("..." if len(resume_text) > 4000 else ""))

st.markdown("---")

# ---------------------------------------------------------------
# Tabs / Features
# ---------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(
    ["🔍 Analyze & ATS Score", "✨ Improve Resume", "✉️ Cover Letter", "🎤 Interview Prep"]
)


def run(task_prompt: str, spinner: str):
    if not api_key:
        st.error("Please enter your Groq API key in the sidebar.")
        return
    if not resume_text:
        st.warning("Please upload or paste your resume first.")
        return
    with st.spinner(spinner):
        try:
            result = ask_groq(api_key, model, SYSTEM_PROMPT, task_prompt, temperature)
            st.markdown(f'<div class="card">', unsafe_allow_html=True)
            st.markdown(result)
            st.markdown("</div>", unsafe_allow_html=True)
            st.download_button(
                "⬇️ Download result",
                result,
                file_name="resume_assistant_result.md",
                mime="text/markdown",
            )
        except Exception as e:
            st.error(f"Something went wrong: {e}")


jd_block = f"\n\nJOB DESCRIPTION:\n{job_desc}" if job_desc.strip() else ""

with tab1:
    st.write("Get an ATS-style score, strengths, weaknesses and missing keywords.")
    if st.button("Analyze my resume", key="analyze"):
        run(
            f"""Analyze this resume{' against the job description' if job_desc.strip() else ''}.
Provide:
1. Overall ATS score out of 100 with a short justification
2. Top strengths
3. Weaknesses / red flags
4. Missing keywords and skills{' relative to the job description' if job_desc.strip() else ''}
5. Formatting and clarity issues
6. A prioritized list of 5 concrete fixes

RESUME:
{resume_text}{jd_block}""",
            "Analyzing your resume...",
        )

with tab2:
    st.write("Rewrite bullet points to be stronger, quantified and ATS-friendly.")
    section = st.selectbox(
        "What should I improve?",
        ["Entire resume", "Professional summary", "Work experience bullets", "Skills section"],
    )
    if st.button("Improve my resume", key="improve"):
        run(
            f"""Improve the following part of this resume: {section}.
Use strong action verbs, quantify impact where the resume already gives numbers,
and keep everything truthful. Show the improved version, then briefly list what you changed.
{'Tailor the wording to the job description.' if job_desc.strip() else ''}

RESUME:
{resume_text}{jd_block}""",
            "Rewriting...",
        )

with tab3:
    st.write("Generate a personalized cover letter.")
    c1, c2 = st.columns(2)
    company = c1.text_input("Company name")
    role = c2.text_input("Job title")
    tone = st.select_slider("Tone", ["Formal", "Professional", "Friendly", "Enthusiastic"], value="Professional")
    if st.button("Write cover letter", key="cover"):
        run(
            f"""Write a one-page cover letter in a {tone.lower()} tone for the role "{role or 'the position'}"
at "{company or 'the company'}". Use only facts from the resume.

RESUME:
{resume_text}{jd_block}""",
            "Writing your cover letter...",
        )

with tab4:
    st.write("Practice with likely interview questions and sample answers.")
    n_q = st.slider("Number of questions", 3, 12, 6)
    if st.button("Generate interview questions", key="interview"):
        run(
            f"""Create {n_q} likely interview questions (mix of technical, behavioral and
resume-specific) for this candidate{' and this job' if job_desc.strip() else ''}.
For each question give a short tip and a strong sample answer based on the resume.

RESUME:
{resume_text}{jd_block}""",
            "Preparing interview questions...",
        )

st.markdown("<br><center><small>Made with ❤️ using Streamlit & Groq</small></center>", unsafe_allow_html=True)
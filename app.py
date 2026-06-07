import os
import uuid
import streamlit as st
import logging
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq
from streamlit_option_menu import option_menu
from passlib.context import CryptContext

# LangChain
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import CharacterTextSplitter

# Shared utilities
from utils.db import init_db, create_user, login_user, get_usage
from utils.content import render_content_page
from utils.ui import build_menu_styles

# ---------------- LOGGING ----------------
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ---------------- ENV (Works on local and Streamlit Cloud) ----------------
# On local: uses .streamlit/secrets.toml
# On Streamlit Cloud: uses secrets dashboard
load_dotenv()

@st.cache_resource
def get_groq_client():
    """Initialize Groq client with API key from secrets"""
    try:
        # Try Streamlit secrets first (Streamlit Cloud), then environment
        if "GROQ_API_KEY" in st.secrets:
            api_key = st.secrets["GROQ_API_KEY"]
        else:
            api_key = os.getenv("GROQ_API_KEY")
        
        if not api_key:
            logger.error("GROQ_API_KEY not configured")
            st.error("❌ API Key not configured. Please add GROQ_API_KEY to .streamlit/secrets.toml (local) or Streamlit Cloud dashboard.")
            st.stop()
        
        client = Groq(api_key=api_key)
        logger.info("Groq client initialized successfully")
        return client
    except Exception as e:
        logger.error(f"Failed to initialize Groq client: {e}")
        st.error("❌ Failed to initialize AI client. Please check your API key.")
        st.stop()

client = get_groq_client()

st.set_page_config(page_title="AI Content Pro+", layout="wide")

# ---------------- TEMP FILE CLEANUP ----------------
def cleanup_temp_files():
    """Clean up temporary PDF files"""
    try:
        temp_files = Path(".").glob("temp_*.pdf")
        for file in temp_files:
            if file.exists():
                file.unlink()
                logger.info(f"Cleaned up {file}")
    except Exception as e:
        logger.warning(f"Error cleaning temp files: {e}")

# Run cleanup on app start
cleanup_temp_files()

# ---------------- PASSWORD ----------------
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

# ---------------- DATABASE ----------------
init_db()

# ---------------- SESSION ----------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# ---------------- LOGIN ----------------
def login():
    st.title("🔐 AI Content Pro+")

    choice = option_menu(
        menu_title=None,
        options=["Login", "Signup"],
        icons=["house", "create"],
        orientation="horizontal",
        styles=build_menu_styles(
            bg_color="#f5b1b4",
            selected_bg="#e35252",
            text_color="#111111",
            icon_color="#0e0e0e",
        ),
    )

    username = st.text_input("Username")
    email = st.text_input("Email (optional)")
    password = st.text_input("Password", type="password")

    if choice == "Signup":
        if st.button("Create Account", use_container_width=True):
            success, message = create_user(username, email, password, pwd_context)
            if success:
                st.success(f"✅ {message}")
            else:
                st.error(f"❌ {message}")

    else:
        if st.button("Login", use_container_width=True):
            if login_user(username, email, password, pwd_context, st.session_state):
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("❌ Invalid credentials")

if not st.session_state.logged_in:
    login()
    st.stop()

# ---------------- TOP NAVIGATION ----------------
selected = option_menu(
    menu_title=None,
    options=["Dashboard", "Instagram", "YouTube", "Ideas", "Profile"],
    icons=["house", "instagram", "youtube", "lightbulb", "person"],
    orientation="horizontal",
    styles=build_menu_styles(
        bg_color="#bd834a",
        selected_bg="#402b02",
        text_color="#ebf1f3",
        icon_color="#ebf1f3",
    ),
)

page = selected


# ---------------- RAG ----------------
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

def process_file(uploaded_file):
    """Process uploaded PDF file for RAG"""
    if not uploaded_file:
        return None
    
    try:
        # Validate file size
        if uploaded_file.size > MAX_FILE_SIZE:
            st.error(f"File too large. Maximum size is {MAX_FILE_SIZE / 1024 / 1024:.0f}MB")
            return None
        
        file_path = f"temp_{uuid.uuid4()}.pdf"
        with open(file_path, "wb") as f:
            f.write(uploaded_file.read())

        loader = PyPDFLoader(file_path)
        docs = loader.load()

        if not docs:
            st.warning("No content found in PDF")
            return None

        splitter = CharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        chunks = splitter.split_documents(docs)

        embeddings = HuggingFaceEmbeddings()
        db = FAISS.from_documents(chunks, embeddings)

        logger.info(f"PDF processed successfully: {uploaded_file.name}")
        return db
    
    except Exception as e:
        logger.error(f"Error processing PDF: {e}")
        st.error(f"Error processing PDF: {str(e)[:100]}")
        return None


def get_context(db, query):
    """Retrieve relevant context from vector store"""
    if db:
        try:
            results = db.similarity_search(query, k=2)
            return "\n".join([r.page_content for r in results])
        except Exception as e:
            logger.error(f"Error retrieving context: {e}")
            return ""
    return ""

LIMIT = 10

# ---------------- CONTENT PAGES ----------------
CONTENT_PAGES = {
    "Instagram": {
        "title": "📸 Instagram Generator",
        "input_placeholder": "Enter your content idea...",
        "prompt_template": "{context}\nInstagram content for {topic}",
        "spinner_text": "Generating content...",
        "content_type": "Instagram content",
        "button_label": "Generate",
    },
    "YouTube": {
        "title": "🎬 YouTube Generator",
        "input_placeholder": "Enter video idea...",
        "prompt_template": "{context}\nYouTube script for {topic}",
        "spinner_text": "Generating script...",
        "content_type": "YouTube script",
        "button_label": "Generate",
    },
    "Ideas": {
        "title": "💡 Ideas Generator",
        "input_placeholder": "Enter niche or topic...",
        "prompt_template": "{context}\n10 ideas for {topic}",
        "spinner_text": "Generating ideas...",
        "content_type": "Ideas",
        "button_label": "Generate Ideas",
    },
}

# ---------------- DASHBOARD ----------------
if page == "Dashboard":
    st.title("📊 Dashboard")

    usage = get_usage(st.session_state.user)
    remaining = LIMIT - usage

    # Create outer columns for centering
    left, center, right = st.columns([1, 2, 1])

    with center:
        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Usage", usage)

        with col2:
            st.metric("Limit", LIMIT)

        with col3:
            st.metric("Remaining", remaining)

        st.info("🚀 Your AI Content Engine is ready!")

# ---------------- CONTENT GENERATION (Instagram / YouTube / Ideas) ----------------
elif page in CONTENT_PAGES:
    cfg = CONTENT_PAGES[page]
    render_content_page(
        **cfg,
        client=client,
        limit=LIMIT,
        process_file_fn=process_file,
        get_context_fn=get_context,
    )

# ---------------- PROFILE ----------------
elif page == "Profile":
    st.title("👤 Profile")

    col1, col2 = st.columns(2)
    with col1:
        st.write(f"Username: {st.session_state.user}")
    with col2:
        st.write(f"Email: {st.session_state.email}")

    if st.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()

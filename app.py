
import streamlit as st
import ollama
import json
import os
import math
import re
import urllib.request

import database
from pdf_reader import extract_text_from_pdf


# ==================================================
# 1. CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Offline AI Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

VECTOR_FILE = "vector_store.json"

CHAT_MODEL = "llama3.2:1b"
EMBED_MODEL = "nomic-embed-text"
GROQ_MODEL = "openai/gpt-oss-20b"


def get_groq_api_key():
    """Read the optional hosted-model key from env or Streamlit secrets."""
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if api_key:
        return api_key

    try:
        return str(st.secrets.get("GROQ_API_KEY", "")).strip()
    except Exception:
        # Local runs without secrets should continue to use Ollama.
        return ""


def hosted_model_enabled():
    return bool(get_groq_api_key())


# ==================================================
# 2. CUSTOM CSS
# ==================================================

st.markdown("""
<style>

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1400px;
}

section[data-testid="stSidebar"] {
    min-width: 270px;
    max-width: 270px;
}

section[data-testid="stSidebar"] > div {
    padding-top: 1.5rem;
}

.main-heading {
    font-size: 30px;
    font-weight: 700;
    margin-bottom: 5px;
}

.sub-heading {
    color: gray;
    font-size: 14px;
    margin-bottom: 20px;
}

[data-testid="stChatMessage"] {
    border-radius: 12px;
    padding: 12px;
}

.stButton button {
    border-radius: 9px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 3. DATABASE
# ==================================================

database.create_tables()


# ==================================================
# 4. SESSION STATE
# ==================================================

defaults = {
    "pdf_chunks": [],
    "pdf_names": [],
    "messages": [],
    "conversation_id": None,
    "vector_loaded": False
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# 5. LOAD VECTOR STORE
# ==================================================

def load_vector_store():

    if not os.path.exists(VECTOR_FILE):
        return

    try:

        with open(VECTOR_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        for index, item in enumerate(data):

            item.setdefault(
                "source",
                "Previously processed PDF"
            )

            item.setdefault("chunk_id", index)

        st.session_state.pdf_chunks = data

        st.session_state.pdf_names = sorted(
            set(item["source"] for item in data)
        )

    except Exception as e:

        st.error(f"Vector database error: {e}")


if not st.session_state.vector_loaded:

    load_vector_store()

    st.session_state.vector_loaded = True


# ==================================================
# 6. SAVE VECTOR STORE
# ==================================================

def save_vector_store():

    with open(VECTOR_FILE, "w", encoding="utf-8") as file:

        json.dump(
            st.session_state.pdf_chunks,
            file
        )


# ==================================================
# 7. TEXT CHUNKING
# ==================================================

def split_text(text, chunk_size=200, overlap=30):

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        if chunk.strip():
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


# ==================================================
# 8. EMBEDDINGS
# ==================================================

def get_embedding(text):

    response = ollama.embed(
        model=EMBED_MODEL,
        input=text
    )

    return response.embeddings[0]


# ==================================================
# 9. PROCESS PDF
# ==================================================

def process_pdf(uploaded_pdf):

    try:

        st.write(f"Reading: {uploaded_pdf.name}")

        extracted_text = extract_text_from_pdf(uploaded_pdf)

        if not extracted_text.strip():

            st.warning(
                f"No text found in {uploaded_pdf.name}"
            )

            return 0

        chunks = split_text(extracted_text)

        new_chunks = []

        progress = st.progress(0)

        use_hosted_model = hosted_model_enabled()

        for i, chunk in enumerate(chunks):

            embedding = None if use_hosted_model else get_embedding(chunk)

            new_chunks.append({

                "chunk_id": i,

                "source": uploaded_pdf.name,

                "text": chunk,

                "embedding": embedding

            })

            progress.progress((i + 1) / len(chunks))

        st.session_state.pdf_chunks.extend(new_chunks)

        st.session_state.pdf_names.append(uploaded_pdf.name)

        if not use_hosted_model:
            save_vector_store()

        st.success(
            f"{uploaded_pdf.name} processed successfully! "
            f"{len(new_chunks)} chunks created."
        )

        return len(new_chunks)

    except Exception as e:

        st.error(f"PDF processing error: {e}")

        return 0


# ==================================================
# 10. COSINE SIMILARITY
# ==================================================

def cosine_similarity(a, b):

    dot_product = sum(
        x * y for x, y in zip(a, b)
    )

    magnitude_a = math.sqrt(
        sum(x * x for x in a)
    )

    magnitude_b = math.sqrt(
        sum(y * y for y in b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        return 0

    return dot_product / (magnitude_a * magnitude_b)


# ==================================================
# 11. SEARCH PDF
# ==================================================

def search_pdf(question, top_k=4):

    stored_data = st.session_state.pdf_chunks

    if not stored_data:
        return []

    if hosted_model_enabled():
        query_terms = set(re.findall(r"\w+", question.lower()))
        results = []

        for index, item in enumerate(stored_data):
            text = item.get("text", "")
            text_terms = re.findall(r"\w+", text.lower())
            if not text_terms:
                continue

            term_counts = {}
            for term in text_terms:
                term_counts[term] = term_counts.get(term, 0) + 1

            score = sum(term_counts.get(term, 0) for term in query_terms)
            if score:
                results.append({
                    "chunk_id": item.get("chunk_id", index),
                    "source": item.get("source", "Uploaded PDF"),
                    "text": text,
                    "score": score / math.sqrt(len(text_terms))
                })

        results.sort(key=lambda result: result["score"], reverse=True)
        return results[:top_k]

    question_embedding = get_embedding(question)

    results = []

    for index, item in enumerate(stored_data):

        score = cosine_similarity(
            question_embedding,
            item["embedding"]
        )

        results.append({

            "chunk_id": item.get("chunk_id", index),

            "source": item.get(
                "source",
                "Previously processed PDF"
            ),

            "text": item["text"],

            "score": score

        })

    results.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return results[:top_k]


# ==================================================
# 12. AI ANSWER GENERATION
# ==================================================

def generate_answer(question, previous_messages, assistant_mode):

    try:

        context = ""

        # Retrieve PDF information
        if st.session_state.pdf_chunks:

            results = search_pdf(question)

            for result in results:

                context += (
                    f"\nSource: {result['source']}\n"
                    f"Content: {result['text']}\n"
                )

        # PYTHON CODE ASSISTANT
        if assistant_mode == "Python Code Assistant":

            system_prompt = f"""
You are an expert Python programming assistant.

Your job is to help users learn and write Python.

You must be able to:

1. Generate Python programs.
2. Explain code line by line.
3. Debug Python errors.
4. Correct incorrect code.
5. Explain Python concepts.
6. Teach Python programming to beginners.
7. Give coding interview questions.
8. Explain algorithms and data structures.

When writing Python code:

- Use correct Python syntax.
- Use simple variable names.
- Write beginner-friendly code.
- Include comments where useful.
- Provide complete runnable code.
- Explain the code after the code block.

When debugging:

- Identify the error.
- Explain why the error happens.
- Provide corrected code.

If the user asks about an uploaded PDF,
use the PDF context when relevant.

PDF CONTEXT:
{context}
"""

        # GENERAL AI ASSISTANT
        else:

            system_prompt = f"""
You are a helpful offline AI assistant.

Answer questions clearly and accurately.

Use uploaded PDF context when relevant.

If the answer is not available in the
provided PDF context, say so.

Do not invent information.

PDF CONTEXT:
{context}
"""

        messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]

        # Previous conversation
        for message in previous_messages[-10:]:

            messages.append({

                "role": message["role"],

                "content": message["content"]

            })

        messages.append({

            "role": "user",

            "content": question

        })

        api_key = get_groq_api_key()
        if api_key:
            request_body = json.dumps({
                "model": GROQ_MODEL,
                "messages": messages,
                "temperature": 0.4
            }).encode("utf-8")
            request = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=request_body,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                method="POST"
            )

            with urllib.request.urlopen(request, timeout=90) as response:
                result = json.loads(response.read().decode("utf-8"))

            return result["choices"][0]["message"]["content"]

        response = ollama.chat(model=CHAT_MODEL, messages=messages)
        return response["message"]["content"]

    except Exception as e:

        return f"Error generating answer: {e}"


# ==================================================
# 13. NEW CHAT
# ==================================================

def start_new_chat():

    if hosted_model_enabled():
        conversation_id = "hosted-session"
    else:
        conversation_id = database.create_conversation("New Chat")

    st.session_state.conversation_id = conversation_id

    st.session_state.messages = []


# ==================================================
# 14. LOAD CONVERSATION
# ==================================================

if st.session_state.conversation_id is None:

    if hosted_model_enabled():
        st.session_state.conversation_id = "hosted-session"
        st.session_state.messages = []
    else:
        conversations = database.get_conversations()

        if conversations:

            first = conversations[0]

            st.session_state.conversation_id = first["id"]

            st.session_state.messages = database.load_messages(
                first["id"]
            )

        else:

            start_new_chat()


# ==================================================
# 15. SIDEBAR
# ==================================================

with st.sidebar:

    st.markdown(
        '<div style="font-size:23px;font-weight:bold;">'
        '🤖 Offline AI Assistant</div>',
        unsafe_allow_html=True
    )

    st.divider()

    # New chat
    if st.button("➕ New Chat", use_container_width=True):

        start_new_chat()

        st.rerun()

    st.divider()

    # ASSISTANT MODE
    st.subheader("🤖 Assistant Mode")

    assistant_mode = st.selectbox(
        "Choose your assistant",
        [
            "General AI Assistant",
            "Python Code Assistant"
        ]
    )

    st.divider()

    # PDF UPLOAD
    st.subheader("📄 Upload PDFs")

    uploaded_pdfs = st.file_uploader(

        "Select PDF files",

        type=["pdf"],

        accept_multiple_files=True

    )

    if st.button("Process PDFs", use_container_width=True):

        if uploaded_pdfs:

            total_chunks = 0

            for uploaded_pdf in uploaded_pdfs:

                if uploaded_pdf.name in st.session_state.pdf_names:

                    st.info(
                        f"{uploaded_pdf.name} is already processed."
                    )

                    continue

                total_chunks += process_pdf(uploaded_pdf)

            st.success(
                f"Processing completed. Total new chunks: {total_chunks}"
            )

        else:

            st.warning("Please upload PDF files first.")

    st.divider()

    # PROCESSED DOCUMENTS
    st.subheader("📚 Processed Documents")

    if st.session_state.pdf_names:

        for name in sorted(set(st.session_state.pdf_names)):

            st.write(f"📄 {name}")

        st.caption(
            f"Total chunks: {len(st.session_state.pdf_chunks)}"
        )

        if st.button("🗑️ Remove All PDFs", use_container_width=True):

            st.session_state.pdf_chunks = []

            st.session_state.pdf_names = []

            if not hosted_model_enabled() and os.path.exists(VECTOR_FILE):
                os.remove(VECTOR_FILE)

            st.success("All PDF data removed.")

            st.rerun()

    else:

        st.info("No PDFs processed yet.")

    st.divider()

    # CHAT HISTORY
    st.subheader("💬 Chat History")

    conversations = [] if hosted_model_enabled() else database.get_conversations()

    if hosted_model_enabled():
        st.caption("Cloud chat history is private to this browser session.")

    for conversation in conversations:

        col1, col2 = st.columns([5, 1])

        with col1:

            if st.button(
                conversation["title"],
                key=f"chat_{conversation['id']}",
                use_container_width=True
            ):

                st.session_state.conversation_id = conversation["id"]

                st.session_state.messages = database.load_messages(
                    conversation["id"]
                )

                st.rerun()

        with col2:

            if st.button(
                "🗑️",
                key=f"delete_{conversation['id']}"
            ):

                database.delete_conversation(
                    conversation["id"]
                )

                if (
                    st.session_state.conversation_id
                    == conversation["id"]
                ):

                    st.session_state.conversation_id = None

                    st.session_state.messages = []

                st.rerun()


# ==================================================
# 16. MAIN CHAT SCREEN
# ==================================================

if assistant_mode == "Python Code Assistant":

    heading = "🐍 Python Code Assistant"

    subtitle = "Generate • Explain • Debug • Learn Python"

else:

    heading = "🤖 Your Personal AI Assistant"

    subtitle = "Private • Offline • Powered by Ollama and RAG"


if hosted_model_enabled():
    subtitle = "Hosted AI powered by Groq"
    st.info(
        "Cloud mode sends prompts and relevant PDF text to Groq for "
        "processing. Uploaded documents and chat history stay private "
        "to each browser session."
    )

st.markdown(
    f'<div class="main-heading">{heading}</div>',
    unsafe_allow_html=True
)

st.markdown(
    f'<div class="sub-heading">{subtitle}</div>',
    unsafe_allow_html=True
)

st.divider()


# ==================================================
# 17. DISPLAY CHAT HISTORY
# ==================================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# ==================================================
# 18. CHAT INPUT
# ==================================================

if assistant_mode == "Python Code Assistant":

    placeholder = "Ask a Python programming question..."

else:

    placeholder = "Message your Offline AI Assistant..."


question = st.chat_input(placeholder)


if question:

    # Save user message
    st.session_state.messages.append({

        "role": "user",

        "content": question

    })

    if not hosted_model_enabled():
        database.save_message(
            st.session_state.conversation_id,
            "user",
            question
        )

    with st.chat_message("user"):

        st.markdown(question)

    # Generate assistant response
    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            answer = generate_answer(

                question,

                st.session_state.messages[:-1],

                assistant_mode

            )

            st.markdown(answer)

    # Save assistant response
    st.session_state.messages.append({

        "role": "assistant",

        "content": answer

    })

    if not hosted_model_enabled():
        database.save_message(
            st.session_state.conversation_id,
            "assistant",
            answer
        )

    # Update conversation title
    if not hosted_model_enabled() and len(st.session_state.messages) == 2:

        database.update_title(

            st.session_state.conversation_id,

            question[:35]

        )

    st.rerun()

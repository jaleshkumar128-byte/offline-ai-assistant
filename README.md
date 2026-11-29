# Offline AI Assistant

A Streamlit chatbot with two modes: private local inference with Ollama, or hosted inference with Groq for a public Streamlit deployment. It includes a general assistant, a Python coding assistant, chat history, and PDF question answering.

**Live app:** [Open Offline AI Assistant](https://offline-ai-assistant-fv9qs8pjgy2xkernmw2ksw.streamlit.app/)

## Features

- Chat locally with the `llama3.2:1b` model running on your computer.
- In hosted mode, use Groq's `openai/gpt-oss-20b` chat model.
- Upload PDFs and search their contents locally with `nomic-embed-text`; hosted mode uses lightweight keyword retrieval.
- Keep separate conversations in a local SQLite database.
- Run the app locally without sending prompts or PDF contents to a hosted AI service.

## Requirements

- Windows, macOS, or Linux
- Python 3.10 or newer
- [Ollama](https://ollama.com/download) installed and running
- The Ollama models `llama3.2:1b` and `nomic-embed-text`

Pull the models once:

```bash
ollama pull llama3.2:1b
ollama pull nomic-embed-text
```

## Run locally

From the project folder, create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install and start the app:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Ollama must be running on the same computer while you use the app. The app normally connects to Ollama at its default local address.

## PDF OCR

Text-based PDFs work with the included `pypdf` dependency. Scanned PDFs need Poppler (`pdftoppm`) and Tesseract OCR. The current OCR helper is configured with a Windows Tesseract path (`C:\\Program Files\\Tesseract-OCR\\tesseract.exe`), so change `TESSERACT_PATH` in `pdf_reader.py` to match your installation on Windows; on macOS/Linux, configure the path for your system as well.

## Streamlit deployment

The app is deployed at the live link above using [Streamlit Community Cloud](https://share.streamlit.io/). At the time this README was updated, opening the link without a Streamlit login redirected to sign-in. To let anyone view it, set its sharing option to **This app is public and searchable** in the app's Streamlit settings.

The hosted chatbot uses Groq for inference. Its API key belongs in Streamlit's secret settings, never in this repository. If redeploying, configure `GROQ_API_KEY` in Streamlit secrets before launching the app. Streamlit hosts the interface; it does not replace the model API.

The app uses Groq's hosted model in cloud mode and keeps each visitor's chat and uploaded PDF text in that visitor's browser session. Prompts and relevant PDF text are sent to Groq to generate answers. Local runs without `GROQ_API_KEY` continue to use Ollama. Never commit the API key to GitHub.

Chat history and the PDF vector store are local files and are excluded from Git by `.gitignore`. Do not commit private documents or chat data.

## Project files

- `app.py` — Streamlit interface and chatbot flow
- `database.py` — local SQLite chat history
- `pdf_reader.py` — PDF text extraction and optional OCR
- `rag.py` — standalone retrieval-augmented generation helpers

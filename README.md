# Offline AI Assistant

A local Streamlit chatbot powered by Ollama. It includes a general assistant, a Python coding assistant, chat history, and PDF question answering with locally generated embeddings.

## Features

- Chat with the `llama3.2:1b` model running on your computer.
- Upload PDFs and search their contents using `nomic-embed-text` embeddings.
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

## Public repository and hosted demo

The source can be shared in a public GitHub repository. GitHub stores the code; it does not run the chatbot.

This version is designed to run locally because it calls Ollama at `localhost` for chat and embeddings. A hosted Streamlit page cannot reach Ollama on your personal computer, and Streamlit Community Cloud does not provide the local Ollama models this app expects. To offer a working public chatbot link, the app needs to be adapted to a hosted inference service or deployed together with a publicly reachable model server. Do not expose your personal Ollama server directly to the internet.

Chat history and the PDF vector store are local files and are excluded from Git by `.gitignore`. Do not commit private documents or chat data.

## Project files

- `app.py` — Streamlit interface and chatbot flow
- `database.py` — local SQLite chat history
- `pdf_reader.py` — PDF text extraction and optional OCR
- `rag.py` — standalone retrieval-augmented generation helpers

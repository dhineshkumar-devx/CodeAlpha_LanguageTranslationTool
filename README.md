# Language Translation Tool — CodeAlpha AI Internship (Task 1)

A modern, full-stack **Language Translation Tool** built with **FastAPI**, **aiohttp**, **Microsoft Edge Neural TTS (`edge-tts`)**, and a responsive dark/light web interface.

Developed as **Task 1** for the **CodeAlpha Artificial Intelligence Internship**.

---

## Features

- **Clean Interactive UI**: Dual-pane translation workspace with Dark/Light mode toggle, character counter, sample phrases, and keyboard shortcut (`Ctrl + Enter`).
- **38+ Languages + Auto-Detect**: Supports English, Tamil, Hindi, Spanish, French, German, Japanese, Korean, Chinese (Simplified & Traditional), Arabic, and more, plus a 1-click **Swap Languages** button.
- **Multi-Engine Translation API**:
  - **Google Translate** (zero-config endpoint by default, or Official Google Cloud Translation API v2 when `GOOGLE_TRANSLATE_API_KEY` is configured)
  - **Microsoft Translator** (Official Azure Cognitive Services Translator API v3 when `MICROSOFT_TRANSLATOR_KEY` is configured)
  - **MyMemory Translation API** fallback
- **Copy to Clipboard**: One-click copy button with instant confirmation state.
- **Neural Text-to-Speech (TTS)**: Listen to both source text and translated output using `edge-tts` neural voices (with automatic browser Web Speech API fallback).
- **Translation History**: Stores recent translations locally in the browser (`localStorage`) for quick recall.

---

## Project Structure

```text
CodeAlpha_LanguageTranslationTool/
├── app.py                  # FastAPI backend & REST API routes
├── translator.py           # Google, Microsoft & MyMemory translation service
├── tts_service.py          # Neural Text-to-Speech synthesis via edge-tts
├── languages.py            # Supported languages & TTS voice catalog
├── requirements.txt        # Python dependencies
├── .env.example            # Optional API key template
├── tests/
│   └── test_translator.py  # Unit tests
└── static/
    ├── index.html          # Translator web UI
    ├── styles.css          # Dark/Light theme styling
    └── app.js              # Frontend state, API calls, TTS & history
```

---

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/dhineshkumar-devx/CodeAlpha_LanguageTranslationTool.git
cd CodeAlpha_LanguageTranslationTool
```

### 2. Install dependencies

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Optional: Configure Official API Keys

The tool works **out of the box** with zero configuration. If you want to use official Google Cloud or Microsoft Azure Translator keys, copy `.env.example` to `.env` and add your credentials:

```bash
cp .env.example .env
```

```env
GOOGLE_TRANSLATE_API_KEY=your_google_cloud_api_key
MICROSOFT_TRANSLATOR_KEY=your_azure_translator_key
MICROSOFT_TRANSLATOR_REGION=global
```

### 4. Run the application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:8000
```

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the web UI |
| `GET` | `/api/health` | Health check |
| `GET` | `/api/languages` | Lists supported languages and configured API engines |
| `POST` | `/api/translate` | Translates text (`text`, `source_lang`, `target_lang`, `provider`) |
| `POST` | `/api/tts` | Synthesizes MP3 speech audio (`text`, `lang`) |

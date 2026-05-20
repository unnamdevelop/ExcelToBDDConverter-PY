# BDD Feature Generator — Python / FastAPI

Convert Excel or Word test cases into BDD Gherkin `.feature` files using GPT-4o.

## Project Structure

```
BDDFeatureGenerator/
├── main.py              # FastAPI app — routes + static file serving
├── parser.py            # Excel (.xlsx/.xls) & Word (.docx) file parsing
├── prompt_builder.py    # Builds the GPT-4o prompt (52 BDD rules + format)
├── llm.py               # Async OpenAI GPT-4o call + JSON response parser
├── gherkin.py           # .feature file builder (used for download)
├── .env                 # Your OpenAI API key (never committed to git)
├── requirements.txt     # Python dependencies
└── static/
    ├── index.html       # UI — identical to original
    ├── css/styles.css   # Original styles
    └── js/
        ├── app.js       # Sends FormData to POST /convert (modified)
        ├── fileParser.js# Client-side file preview (unchanged)
        ├── gherkin.js   # Gherkin renderer + download (unchanged)
        └── rules.js     # 52 BDD rules for textarea (unchanged)
```

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set your OpenAI API key

Open `.env` and replace the placeholder:

```
OPENAI_API_KEY=sk-your-actual-key-here
```

Get your key from: https://platform.openai.com/api-keys

### 3. Run the server

```bash
uvicorn main:app --reload
```

Then open: **http://localhost:8000**

## How It Works

1. Upload an Excel or Word file in the UI
2. The UI previews the file client-side (no server round-trip)
3. On "Convert to BDD", the file + options are sent to `POST /convert`
4. Python backend parses the file, builds the GPT-4o prompt, calls OpenAI
5. GPT-4o returns a JSON array of scenario objects
6. The UI renders the Gherkin output — copy or download as `.feature`

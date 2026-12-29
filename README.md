# ZAIO Student Assistant

Ask one question and receive a supporting passage and its PDF page or website URL. If retrieval fails, the API returns the exact required refusal with a null source. This is a standalone Python implementation.

## Start in VS Code

Extract the private ZIP first. Open the capstone folder in VS Code and choose Git Bash. Use 64-bit Python 3.12. The initial setup downloads dependencies, MiniLM and a roughly 491 MB Qwen model. No API key is needed.

```bash
py -3.12 -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
python -m pip install --only-binary=llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu -r requirements.txt
python setup_model.py
python ingest.py
python -m uvicorn app:app --port 8000
```

On Linux or macOS, use python3.12 instead of py -3.12 and activate with source .venv/bin/activate. If the package installer cannot locate a compatible llama-cpp-python wheel, install CMake and a C++ compiler (Visual Studio Build Tools with Desktop development with C++ on Windows), then run python -m pip install -r requirements.txt.

The private copy includes data/handbook.pdf. After cloning from Git, create data and add your own authorised copy at that path before running ingestion. Use the original March 2026 edition to reproduce the page checks. For a later session activate the environment again and start uvicorn. Rebuild after source changes and restart the API.

## Try the API

Open http://127.0.0.1:8000/docs and expand POST /ask. Choose Try it out, enter the JSON below and click Execute. The first response loads both models and may take a while.

```json
{"question":"Where will recorded lectures be posted?"}
```

```json
{"answer":"We will be using Google Classroom as the main LMS to post all recorded lectures.","source":"Student Handbook - Page 13"}
```

Alternatively, run in a second Bash terminal.

```bash
curl -X POST http://127.0.0.1:8000/ask -H 'Content-Type: application/json' -d '{"question":"What courses does ZAIO offer?"}'
```

Questions must contain 1–500 characters after trimming. Invalid input returns HTTP 422. An unsupported question returns HTTP 200.

```json
{"answer":"I could not find that information in the available knowledge base.","source":null}
```

## How it works

1. ingest.py reads PDF pages with pypdf. It crawls up to 18 public ZAIO pages, follows selected internal links, removes menus, forms, footers and scripts and builds a course list from headings. It skips failed requests and requires both source types.
2. Text is divided into 105-word windows with 22 words of overlap. Each row stores the source, physical PDF page or URL and text. MiniLM produces normalized vectors. One FAISS index holds both sources alongside a JSON metadata file.
3. app.py embeds the question, searches up to 65 chunks across both sources and scores passages using cosine similarity and keyword overlap. It checks numeric evidence for date and quantity questions.
4. Qwen2.5 0.5B Instruct runs locally through llama.cpp. It extracts a quote from the best matching source. Only exact candidate passages can be returned. If the model changes the wording, the API uses the highest-ranked eligible extract. If there is no qualifying evidence it refuses. Only the selected source is cited.

The filters can miss paraphrases or accept a related passage that does not fully answer a question. Tables, fragmented sentences and changes to the site can affect accuracy. Scanned pages require OCR first. Keep this student demo local. The PDF and generated index may contain private information. Filtering meeting details is not comprehensive anonymisation.

## Run tests

In an activated terminal in the project folder run the following.

```bash
python -m unittest -v
python evaluate.py
```

unit-results.txt captures the unit run. evaluate.py uses FastAPI TestClient with the real index and local models and overwrites results.md. It checks three questions per category. Review the wording as well as the automated checks. These are API tests. The workflow test only checks its structure.

## Connect n8n

1. Start the API. Run n8n locally on the same machine, for example with npx n8n. Open http://localhost:5678 and import workflow.json from file.
2. Open Receive question and select Listen for test event. Copy the displayed test URL. The command below assumes the standard local address.
3. Run the command while the webhook is listening. The last node sends the API result back to the caller. Repeat for a handbook question and an unknown question, starting the listener each time.

```bash
curl -X POST http://localhost:5678/webhook-test/zaio-ask -H 'Content-Type: application/json' -d '{"question":"What courses does ZAIO offer?"}'
```

The workflow expects native local n8n. In Docker Desktop use host.docker.internal instead of 127.0.0.1 in Ask ZAIO and make sure the container can reach the API. A hosted n8n instance cannot use your laptop's localhost. Keep the workflow inactive outside supervised testing.

## Submission

Keep the ZIP private. Share the Git repository and Loom link with your tutor. The bundled .gitignore excludes data, PDFs, models and virtual environments. Check git status before publishing. Do not show meeting credentials or private pages on camera.

If using a fresh extracted folder without Git history, create an empty private GitHub repository, then run these commands after replacing YOUR-REPO-URL.

```bash
git init -b main
git add .
git status --short
git commit -m "Build ZAIO handbook and website assistant"
git remote add origin YOUR-REPO-URL
git push -u origin main
```

Grant your tutor access if the repository is private. See Loom.md for a recording plan.

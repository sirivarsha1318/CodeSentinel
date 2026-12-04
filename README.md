# CodeSentinel — Review Atelier

Local-first Python code review and pull-request diff analysis platform with an original editorial UI. No paid AI API required.

## Start
```sh
docker compose up --build -d
```
Open http://localhost:8001 and click Analyze code. This port avoids EvalForge's 8000. The sample should produce four findings. Choose unified diff to inspect added lines only. Export a report as JSON.

Alternatively run locally:
```sh
python -m pip install -r requirements.txt
python -m uvicorn app:app --port 8001
```

## Architecture
Browser UI → FastAPI REST API → Python AST and lexical diff analysis → SQLite findings archive.
Optional local LLM summary receives only normalized findings and recommendations, never the submitted source.

## Optional AI
If you already run a compatible local inference server, set CODESENTINEL_MODEL_URL to its local HTTP API base (e.g. http://127.0.0.1:8000/v1, use an available port) and CODESENTINEL_MODEL to its model ID before starting the application. For Docker, configure host.docker.internal and pass the two variables explicitly to the app container. No model is bundled. The summary endpoint has a 30-second timeout, response limit, and rejects non-local hosts. A mocked summary path is tested; real inference has not been verified. Static analysis needs no model.

## Tests
```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
node --check static/app.js
```
18 tests cover AST findings, diff line mapping, review persistence, API validation, and optional AI configuration. Dockerfile and CI workflow included; Docker and browser testing were not run during development.

## Scope
Only Python is supported. Diff review is lexical and may produce false positives; AST review does not resolve aliases or perform data-flow analysis. Findings should be reviewed by a human. Submitted code is never executed and is not persisted, but review names and findings are stored locally. Do not submit confidential code to any external service. GitHub integration is manual via pasted unified diffs; automatic webhooks and PR comments are not implemented. No public deployment or multi-user authentication. Keep the app on localhost.

## Portfolio
Built a local-first code review platform with Python AST analysis, unified diff inspection, severity-ranked recommendations, review history, JSON export, and optional local-model summaries. Implemented FastAPI endpoints, SQLite persistence, an original responsive frontend, Docker configuration, and 18 passing tests.

## Version 2 — hybrid review and patch validation
The Patch validation lab compares original and candidate Python sources, checks syntax, counts resolved and introduced rule findings, and displays a unified diff. It never runs or automatically applies a patch. Static improvement does not establish functional correctness. Candidate and original source are not stored by the patch API.

Optional local AI: install Ollama from its official website, start the desktop app, and download the local coding model:

    ollama pull qwen2.5-coder:1.5b
    docker compose -f compose.yaml -f compose.ai.yaml up --build -d

Open localhost:8001. The AI summary sends normalized findings only; AI patch generation requires explicitly checking the source processing consent box. Docker uses the host inference server; if unreachable, check the local server's availability from Docker without exposing it to the public internet. No cloud API is needed. Model download requires internet and disk space. Real inference is not verified here; the API path was tested using mocks.

Run the detection benchmark with python3 scripts/benchmark.py. Eight small hand-labeled fixtures produced six true-positive labels and no false-positive or false-negative labels here. This is a limited regression benchmark, not a real-world accuracy estimate. 23 automated backend tests pass.
The pull_request GitHub Actions workflow generates a static review JSON artifact from added Python lines. It does not publish PR comments, install dependencies from PR code, or auto-apply fixes. CI has not been executed remotely yet.

# Vibeogram

Vibeogram is a Streamlit app for interactively creating and editing D2 diagrams with an agentic CLI such as OpenAI Codex.

## Requirements

- Python 3.10+
- Streamlit
- The `d2` CLI on `PATH` for rendered SVG previews
- The `codex` CLI on `PATH` for AI-assisted edits

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app stores editable `.d2` files in `diagrams/`.

# EduAgent Backend

FastAPI backend for EduAgent. It provides student profiles, RAG knowledge retrieval, multi-agent resource generation, learning path planning, tutoring, exams, reports, and Markdown export.

## Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The system automatically uses mock mode when no API key is configured.


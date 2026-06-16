# Agent X Backend

The backend service for the Agent X drafting studio. This service is built with FastAPI and provides endpoints for managing topics, notes, drafts, and interfacing with local AI models.

## Technology Stack

- **Framework**: FastAPI
- **Database**: SQLite (via SQLAlchemy)
- **Vector Store**: ChromaDB
- **AI Integration**: Ollama (Local LLM Execution)
- **Document Processing**: PyPDF, Trafilatura
- **Package Management**: uv

## Getting Started

### Prerequisites

Ensure you have [uv](https://github.com/astral-sh/uv) installed on your system.

### Running the Server

Start the FastAPI server using `uv`:

```sh
UV_CACHE_DIR=.uv-cache uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

By default, the application stores its local state (SQLite database and ChromaDB data) in the `.data/` directory.

## Configuration

The application behavior can be customized using the following environment variables:

- `OLLAMA_BASE_URL`: The URL where Ollama is running. Defaults to `http://localhost:11434`.
- `OLLAMA_MODEL`: The LLM model to be used by Ollama. Defaults to `gemma3:4b`.
- `DATABASE_URL`: The connection string for the relational database. Defaults to a local SQLite database under `.data/`.
- `CHROMA_PATH`: The directory path where ChromaDB will persist its data. Defaults to `.data/chroma`.

## API Endpoints

The backend exposes the following primary endpoints. Once the server is running, you can view the complete interactive API documentation at `http://127.0.0.1:8000/docs`.

### System Health

- `GET /health`
- `GET /ollama/health`

### Content Management

- `GET / POST / PATCH / DELETE /topics`
- `GET / POST / PATCH /notes`

### Persona and Generation

- `GET / POST /voice-rules`
- `GET / POST /voice-samples`
- `GET / POST / PATCH /drafts`
- `POST /generate/post`
- `POST /generate/thread`
- `POST /drafts/{draft_id}/refine`

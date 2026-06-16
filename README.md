# Agent X

Agent X is a personal X (formerly Twitter) drafting studio powered by local AI models. It provides a complete environment to research topics, collect notes, define voice rules, and generate structured posts or threads using local LLMs.

## Architecture

The project is structured as a monorepo consisting of two main components:

- **Frontend (`agent-x-ui`)**: A React and Vite-based web application.
- **Backend (`agent-x-backend`)**: A FastAPI Python application interacting with ChromaDB and Ollama.

## Features

- **Topic and Note Management**: Organize research into topics and collect notes.
- **Voice Rules and Samples**: Define the AI's persona and provide samples of past posts to align output with your writing style.
- **Local AI Generation**: Utilize local models via Ollama to generate posts and threads.
- **Draft Refinement**: Iteratively refine drafts using AI before publishing.

## Getting Started

To run the full stack locally, you will need to start both the backend and the frontend applications.

### Prerequisites

- [Bun](https://bun.sh/) (for frontend package management and runtime)
- [uv](https://github.com/astral-sh/uv) (for backend package management)
- [Ollama](https://ollama.com/) (running locally with the `gemma3:4b` model or your preferred model)

### Running the Application

1. **Start the Backend:**
   Navigate to the `agent-x-backend` directory and follow the instructions in the [Backend README](./agent-x-backend/README.md) to start the FastAPI server.

2. **Start the Frontend:**
   Navigate to the `agent-x-ui` directory and follow the instructions in the [UI README](./agent-x-ui/README.md) to launch the React application.

## Documentation

For more detailed information regarding configuration and development, please refer to the respective documentation files:

- [Backend Documentation](./agent-x-backend/README.md)
- [Frontend Documentation](./agent-x-ui/README.md)

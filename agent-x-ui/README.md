# Agent X UI

The frontend web application for the Agent X drafting studio. This user interface provides the tools necessary to manage your content and interact with the AI generation capabilities.

## Technology Stack

- **Framework**: React 19
- **Build Tool**: Vite
- **Routing**: React Router
- **Icons**: Lucide React
- **Package Manager**: Bun

## Getting Started

### Prerequisites

Ensure you have [Bun](https://bun.sh/) installed on your system.
You must also have the backend server running to utilize the application's features.

### Installation and Execution

1. Start the backend server on `http://127.0.0.1:8000`.
2. Run the development server using Bun:

```sh
bun run dev
```

### Configuration

If your backend is running on a different URL or port, you can specify the API base URL using an environment variable:

```sh
VITE_API_BASE_URL=http://127.0.0.1:8000 bun run dev
```

## Development Commands

The following commands are available for development and quality assurance:

- **Start Development Server**: `bun run dev`
- **Lint Codebase**: `bun run lint`
- **Build for Production**: `bun run build`
- **Preview Production Build**: `bun run preview`

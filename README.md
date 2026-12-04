<div align="center">

# Company Brain

### An AI-Powered Enterprise Knowledge Assistant

A company knowledge workspace designed to bring documents together, help employees find information through natural-language questions, and deliver answers grounded in document sources.

<p>
  <a href="https://github.com/mhsakibb/company-brain"><strong>GitHub Repository</strong></a>
</p>

<p>
  <img src="https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React 19" />
  <img src="https://img.shields.io/badge/TypeScript-6-3178C6?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Vite-8-646CFF?style=for-the-badge&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/React_Router-8-CA4245?style=for-the-badge&logo=reactrouter&logoColor=white" alt="React Router" />
</p>

</div>

---

## Overview

Company Brain is an in-development enterprise knowledge assistant. The goal is to make company information easier to access by combining document ingestion, hybrid retrieval, and AI-generated answers with verifiable page-level citations.

The project is being developed around three core capabilities:

1. **Document Registry** — collect and organize company documents from supported sources.
2. **Hybrid Retrieval** — find relevant content using vector and keyword search.
3. **Grounded Question Answering** — answer questions from retrieved document content and provide citations that point to the source document and page.

The current repository contains the initial React frontend foundation and workspace navigation. The backend and core knowledge-retrieval pipeline have not been implemented yet.

## Current Development Status

### Completed so far

- [x] Initialized the Git repository and connected it to GitHub.
- [x] Created the frontend application with React, TypeScript, and Vite.
- [x] Configured Tailwind CSS v4 and the Vite Tailwind plugin.
- [x] Initialized shadcn/ui with the Base UI component library and Nova preset.
- [x] Added React Router for application routing.
- [x] Added reusable UI components for buttons, inputs, labels, and separators.
- [x] Created the authentication layout and the Sign In, Sign Up, and Forgot Password pages.
- [x] Added client-side form validation to the authentication forms.
- [x] Created the shared workspace shell, sidebar navigation, and responsive mobile navigation.
- [x] Added the initial route structure for Ask, Documents, Upload, and Operations.
- [x] Created the first placeholder page for each workspace section.

### Current limitations

The project is still in its early frontend stage. The following items are not functional yet:

- Real account registration, password verification, session management, and Google OAuth.
- Password-reset email delivery.
- Document upload, extraction, indexing, and document registry data.
- Google Drive synchronization and local fixture ingestion.
- Vector search, keyword search, retrieval fusion, and reranking.
- AI-generated answers with real document/page citations.
- Document-level access control between users.
- Live operations metrics and evaluation results.
- MCP server integration.

**Preview sign-in:** The current Sign In form checks that the email has a valid format and that a password is entered, then navigates to `/app/ask`. This is only a temporary frontend preview flow. It does not authenticate an account and must not be treated as secure login. The Google sign-in button, registration submission, and password-reset submission do not call an authentication backend yet.

## Reference UI

The intended first-version interface follows the supplied five-page Company Brain reference screenshots. The target workspace includes:

| Screen | Intended interface |
|---|---|
| Sign In | Split layout with a dark branding panel and a work-account sign-in card. |
| Ask | Conversation area with AI answers and clickable source citations, alongside an answer-explanation panel. |
| Documents | Searchable document registry showing file type, page count, owner, source, updated date, and indexing status. |
| Upload | Document upload area for supported file types, with the same ingestion pipeline used by connected sources. |
| Operations | Retrieval and system-health metrics, plus a recent-questions table. |

The current workspace pages are placeholders and do not yet reproduce all of these reference layouts. Matching the supplied reference UI is the next frontend correction before implementing the Ask experience.

## Technology Stack

### Frontend — currently implemented

| Technology | Purpose |
|---|---|
| React 19 | Component-based user interface |
| TypeScript | Type-safe application code |
| Vite 8 | Frontend development server and build tooling |
| Tailwind CSS v4 | Utility-first styling |
| shadcn/ui with Base UI | Reusable UI components |
| React Router | Client-side navigation |
| Lucide React | Interface icons |

### Backend and AI — planned

The backend architecture is planned around the following tools. These are roadmap choices, not installed or working backend features in the current repository.

| Technology | Planned purpose |
|---|---|
| Python 3.12 | Backend runtime |
| FastAPI | Backend API |
| Gemini API | LLM and embedding provider, subject to free-tier limits |
| LangChain | Document processing and standard RAG integrations |
| LangGraph | Agent orchestration and controlled tool workflows |
| Docling | Document text, table, and page extraction |
| PostgreSQL | Relational data and document metadata |
| Qdrant | Vector storage and similarity search |
| Docker Compose | Local multi-service development environment |
| MCP server | Connection to at least one external tool or service |

The backend components may be adjusted as implementation and testing progress. Any significant architecture change will be documented.

## Application Routes

| Route | Page | Current status |
|---|---|---|
| `/login` | Sign In | Form validation and preview navigation |
| `/register` | Sign Up | Form validation only; no account creation |
| `/forgot-password` | Forgot Password | Email validation only; no reset email |
| `/app/ask` | Ask | Initial placeholder |
| `/app/documents` | Documents | Initial placeholder |
| `/app/upload` | Upload | Initial placeholder |
| `/app/operations` | Operations | Initial placeholder |

Opening `/app` redirects to `/app/ask`. Unknown routes redirect to `/login`.

## Project Structure

```text
company-brain/
└── frontend/
    ├── public/
    ├── src/
    │   ├── assets/
    │   ├── components/
    │   │   ├── auth/
    │   │   │   └── AuthLayout.tsx
    │   │   ├── layout/
    │   │   │   ├── AppHeader.tsx
    │   │   │   ├── AppLayout.tsx
    │   │   │   ├── AppSidebar.tsx
    │   │   │   └── WorkspacePlaceholder.tsx
    │   │   └── ui/
    │   │       ├── button.tsx
    │   │       ├── input.tsx
    │   │       ├── label.tsx
    │   │       └── separator.tsx
    │   ├── lib/
    │   │   └── utils.ts
    │   ├── pages/
    │   │   ├── app/
    │   │   │   ├── AskPage.tsx
    │   │   │   ├── DocumentsPage.tsx
    │   │   │   ├── OperationsPage.tsx
    │   │   │   └── UploadPage.tsx
    │   │   └── auth/
    │   │       ├── ForgotPasswordPage.tsx
    │   │       ├── SignInPage.tsx
    │   │       └── SignUpPage.tsx
    │   ├── App.css
    │   ├── App.tsx
    │   ├── index.css
    │   └── main.tsx
    ├── components.json
    ├── package.json
    ├── package-lock.json
    ├── tsconfig.app.json
    ├── tsconfig.json
    ├── tsconfig.node.json
    └── vite.config.ts
```

## Getting Started

### Prerequisites

- Node.js 24.x (the current development environment uses Node.js 24.12.0)
- npm 11.x (the current development environment uses npm 11.7.0)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/mhsakibb/company-brain.git
cd company-brain
```

### 2. Move into the frontend directory

```bash
cd frontend
```

### 3. Install dependencies

```bash
npm install
```

### 4. Start the development server

```bash
npm run dev
```

Open the local URL printed by Vite in your terminal. The default Vite address is usually:

```text
http://localhost:5173
```

## Available Scripts

Run these commands from the `frontend/` directory.

| Command | Description |
|---|---|
| `npm run dev` | Starts the Vite development server. |
| `npm run build` | Runs the TypeScript build check and creates a production frontend build. |
| `npm run lint` | Runs ESLint across the frontend project. |
| `npm run preview` | Serves the production build locally for preview. |

## Development Roadmap

The next implementation stages are:

- [ ] Correct the shared workspace and authentication layouts to match the supplied reference screenshots.
- [ ] Build the Ask conversation interface and connect it to the backend question-answering endpoint.
- [ ] Implement the document registry with searchable metadata and indexing status.
- [ ] Implement manual document upload and ingestion status feedback.
- [ ] Build the Operations dashboard using actual retrieval and system metrics.
- [ ] Create the FastAPI backend and database services.
- [ ] Add document extraction, page-aware chunking, metadata storage, and duplicate detection.
- [ ] Implement hybrid vector and keyword retrieval, with result fusion.
- [ ] Generate answers from retrieved passages and return verifiable document/page citations.
- [ ] Enforce per-user document ownership and access restrictions.
- [ ] Add Google Drive integration and a local fixture mode for repeatable evaluation.
- [ ] Integrate at least one suitable third-party MCP server.
- [ ] Test the core workflows and prepare the application for deployment.

## Project Principle

The first version will preserve the supplied reference demo's overall user experience while replacing mock interactions with working application features. Interface decisions should be guided by the reference screenshots; functionality and data shown in the completed application should come from the actual backend rather than invented sample results.

---

<div align="center">

**Company Brain** · In active development

</div>

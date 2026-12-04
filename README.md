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

Company Brain is an enterprise knowledge assistant built around three core capabilities:

1. **Document Registry** — organize documents from Google Drive, local fixtures, and manual uploads with metadata and SHA-256 checksum deduplication.
2. **Hybrid Retrieval** — find relevant content using dense + keyword search with Reciprocal Rank Fusion (RRF).
3. **Grounded Question Answering** — answer questions strictly from retrieved document passages and provide clickable page-level citations.

The **First Version (V1)** delivers the complete, responsive (`375px` mobile through `2K` desktop) reference interface and interactive local workspace engine, alongside a typed FastAPI-ready client adapter (`frontend/src/lib/apiClient.ts`) for connecting the Python backend.

## First Version (V1) Status

### Completed in V1

- [x] **Step 1 — Design Tokens, Auth UI & Dark Workspace Shell**
  - Deep-navy palette (`#0C1627`, `#164470`) and `#F5F7FA` workspace canvas matching the reference UI.
  - Split-screen Sign In, Create Account, and Reset Password flows with demo credentials (`mhsakib@gmail.com` / `12345678`), Google sign-in flow, and account registration.
  - Dark navigation sidebar (`Ask`, `Documents`, `Upload`, `Ops`, `Reset demo`) with mobile slide-over drawer (`375px`+), user profile menu, and ACL user switching (`MH Sakib` / `Alex Rivera`).
- [x] **Step 2 — Ask Interface & Interactive Citation Viewer**
  - Two-column `Ask the company brain` workspace with `Conversation` thread, clickable numbered citation chips, and `How this answer was made` breakdown card.
  - Interactive Citation Modal opening the source document page with the cited passage highlighted in a box.
  - Local hybrid RAG matching engine supporting grounded answers, `"I do not know"` refusals, and `"No access"` ACL isolation checks.
- [x] **Step 3 — Document Registry & Upload Pipeline**
  - Searchable `Document registry` (`Filter by name, owner, or type`) with live `ready` / `processing` status filters, responsive table & mobile cards, and Document Metadata Inspector (`source_id`, `drive_file_id`, `mime`, `owner`, `acl`, `revision`, `checksum`).
  - Drag-and-drop & multi-file `Upload a document` page with browser-side SHA-256 checksum deduplication and live indexing into `Documents` and `Ask`.
- [x] **Step 4 — Operations Dashboard & Backend API Contract**
  - Live `Operations` dashboard showing `HIT@5`, `CITATION ACCURACY`, `REFUSALS CORRECT`, `P50 LATENCY`, and dynamically updated `Recent questions`.
  - Typed FastAPI adapter (`frontend/src/lib/apiClient.ts`) ready for `/ask`, `/search`, `/documents`, `/upload`, and `/health`.

### Planned Backend Phase (Next)

The Python backend and containerized services will be implemented in the next phase:

- [ ] FastAPI backend (`/ask`, `/search`, `/documents`, `/upload`, `/ingest`, `/sync`, `/health`)
- [ ] Docling container (`docling-serve-cpu`) for PDF/DOCX/PPTX/XLSX/OCR extraction
- [ ] PostgreSQL metadata + full-text search & Qdrant vector store with RRF fusion
- [ ] Google Drive connector (OAuth + Changes API) and local fixture adapter
- [ ] Free LLM API provider abstraction (`PROVIDER=gemini|groq|openrouter`) with 429 backoff
- [ ] Third-party MCP server integration, evaluation (`eval/questions.csv`), and Streamlit dashboard

## Application Routes

| Route | Page | Status |
|---|---|---|
| `/login` | Sign In | Functional (demo credentials `mhsakib@gmail.com` / `12345678` + registered accounts) |
| `/register` | Create Account | Functional local account creation |
| `/forgot-password` | Reset Password | Form validation & backend-ready notice |
| `/app/ask` | Ask | Functional Q&A, citation popup, ACL & refusal checks |
| `/app/documents` | Document Registry | Searchable table, status filters, metadata inspector |
| `/app/upload` | Upload Document | Drag-and-drop, SHA-256 deduplication, live indexing |
| `/app/operations` | Operations (`/app/ops`) | Live KPI cards & recent questions log |

## Project Structure

```text
company-brain/
├── README.md
└── frontend/
    ├── public/
    ├── src/
    │   ├── components/
    │   │   ├── ask/
    │   │   │   └── CitationModal.tsx
    │   │   ├── auth/
    │   │   │   └── AuthLayout.tsx
    │   │   ├── common/
    │   │   │   └── BrandLogo.tsx
    │   │   ├── documents/
    │   │   │   └── DocumentDetailModal.tsx
    │   │   ├── layout/
    │   │   │   ├── AppLayout.tsx
    │   │   │   ├── AppSidebar.tsx
    │   │   │   └── PageHeader.tsx
    │   │   └── ui/
    │   │       ├── button.tsx
    │   │       ├── input.tsx
    │   │       ├── label.tsx
    │   │       └── separator.tsx
    │   ├── context/
    │   │   ├── BrainContext.tsx
    │   │   └── useBrain.ts
    │   ├── data/
    │   │   └── demoData.ts
    │   ├── lib/
    │   │   ├── apiClient.ts
    │   │   ├── ragEngine.ts
    │   │   ├── uploadPipeline.ts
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
    │   ├── types/
    │   │   └── brain.ts
    │   ├── App.tsx
    │   ├── index.css
    │   └── main.tsx
    ├── components.json
    ├── eslint.config.js
    ├── package.json
    ├── tsconfig.app.json
    ├── tsconfig.json
    ├── tsconfig.node.json
    └── vite.config.ts
```

## Getting Started

### Prerequisites

- Node.js 24.x
- npm 11.x

### Run Locally

```bash
git clone https://github.com/mhsakibb/company-brain.git
cd company-brain/frontend
npm install
npm run dev
```

*(If Windows PowerShell restricts `npm.ps1`, run `npm.cmd run dev` or enable `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`.)*

### Available Scripts (`frontend/`)

| Command | Description |
|---|---|
| `npm run dev` | Starts the Vite development server |
| `npm run build` | Runs `tsc -b` type-checking and builds `dist/` |
| `npm run lint` | Runs ESLint across all TypeScript/React files |
| `npm run preview` | Previews the production build locally |

---

<div align="center">

**Company Brain** · First Version (V1) Complete

</div>

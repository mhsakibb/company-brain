import type {
  BrainDocument,
  ChatMessage,
  OperationLogEntry,
  UserAccount,
} from "@/types/brain";

export const DEMO_USERS: UserAccount[] = [
  {
    id: "user-sakib",
    name: "MH Sakib",
    email: "mhsakib@gmail.com",
    password: "12345678",
    initials: "MS",
    roleLabel: "User · Northwind Labs",
  },
  {
    id: "user-alex",
    name: "Alex Rivera",
    email: "alex@northwind.example",
    password: "password123",
    initials: "AR",
    roleLabel: "Finance Lead · Northwind Labs",
  },
];

export const DEFAULT_USER_ID = "user-sakib";

export const INITIAL_DOCUMENTS: BrainDocument[] = [
  {
    id: "doc-travel-policy",
    sourceId: "src-drive-001",
    driveFileId: "1aBcTravelPolicy2025",
    revision: "rev-4",
    title: "Travel and Expense Policy",
    path: "/Policies/Travel and Expense Policy.pdf",
    typeLabel: "PDF",
    mime: "application/pdf",
    pages: 12,
    ownerId: "user-sakib",
    ownerName: "MH Sakib",
    acl: ["user-sakib"],
    source: "drive",
    updatedAt: "2025-03-04",
    status: "ready",
    checksum: "8f3c91a4d2b0c7e5193a8401f44b2c71",
    pageContents: [
      {
        page: 4,
        heading: "Section 3.2 — International Travel Reimbursement Limits",
        highlightText:
          "The reimbursement limit is USD 1,200 per trip for international travel. A trip above this limit needs pre-approval from your manager and the finance team before booking. Itemized receipts are required within 14 days of return.",
        body:
          "Northwind Labs covers reasonable business travel expenses when employees book through the approved travel portal at least 10 days prior to departure.\n\nThe reimbursement limit is USD 1,200 per trip for international travel. A trip above this limit needs pre-approval from your manager and the finance team before booking. Itemized receipts are required within 14 days of return.\n\nRegional Daily Per Diem Caps:\n• North America & Europe: USD 95 / day for meals\n• Asia-Pacific: USD 80 / day for meals\n• Domestic rail & economy airfare: covered at actual cost with receipt",
      },
      {
        page: 7,
        heading: "Section 5.1 — Non-Reimbursable Expenses",
        highlightText:
          "Personal entertainment, airline seat upgrades without medical clearance, and late-checkout fees not tied to flight schedules are not eligible for reimbursement.",
        body:
          "Employees must separate personal charges from corporate card statements prior to submission.\n\nPersonal entertainment, airline seat upgrades without medical clearance, and late-checkout fees not tied to flight schedules are not eligible for reimbursement.",
      },
    ],
  },
  {
    id: "doc-finance-matrix",
    sourceId: "src-drive-002",
    driveFileId: "1xYzFinanceMatrix2025",
    revision: "rev-2",
    title: "Finance Approval Matrix",
    path: "/Finance/Finance Approval Matrix.xlsx",
    typeLabel: "XLSX",
    mime: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    pages: 3,
    ownerId: "user-sakib",
    ownerName: "MH Sakib",
    acl: ["user-sakib"],
    source: "drive",
    updatedAt: "2025-02-18",
    status: "ready",
    checksum: "2d71e80b4f12a9881c4560e91a32fd08",
    pageContents: [
      {
        page: 2,
        heading: "Sheet 2 — Travel & Vendor Sign-Off Thresholds",
        highlightText:
          "International trips exceeding USD 1,200 require dual sign-off from the reporting manager and Finance Operations before ticket issuance. Approved recurring vendors up to USD 15,000 require Department Head sign-off.",
        body:
          "Approval Tiers (FY 2025):\n• Tier 1 (Up to USD 1,200): Direct Manager approval\n• Tier 2 (USD 1,201 – USD 15,000): Reporting Manager + Finance Operations\n• Tier 3 (Above USD 15,000): VP Finance + Executive Sponsor\n\nInternational trips exceeding USD 1,200 require dual sign-off from the reporting manager and Finance Operations before ticket issuance. Approved recurring vendors up to USD 15,000 require Department Head sign-off.\n\nPre-approved vendor list includes CloudScale Hosting, DocuFlow Systems, and Metro Logistics.",
      },
    ],
  },
  {
    id: "doc-q3-vendor",
    sourceId: "src-upload-003",
    driveFileId: null,
    revision: "rev-1",
    title: "Q3 Vendor Review",
    path: "/Uploads/Q3 Vendor Review.docx",
    typeLabel: "DOCX",
    mime: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    pages: 9,
    ownerId: "user-sakib",
    ownerName: "MH Sakib",
    acl: ["user-sakib"],
    source: "upload",
    updatedAt: "2025-04-02",
    status: "ready",
    checksum: "74b1a09fe23401c8b9910e5f2387d112",
    pageContents: [
      {
        page: 3,
        heading: "Q3 Budget Approval & Vendor Decisions",
        highlightText:
          "The Q3 vendor budget of USD 48,000 was approved by the Finance Committee (chaired by Priya Nair) on April 1, 2025 across Platform Engineering, Operations, and Design Systems.",
        body:
          "Teams reviewed: Platform Engineering, Operations, and Design Systems.\n\nThe Q3 vendor budget of USD 48,000 was approved by the Finance Committee (chaired by Priya Nair) on April 1, 2025 across Platform Engineering, Operations, and Design Systems.\n\nRejected Vendor: Vertex Data Sync was rejected due to missing SOC 2 Type II compliance documentation and a 30-day data retention gap.",
      },
    ],
  },
  {
    id: "doc-onboarding",
    sourceId: "src-fixture-004",
    driveFileId: null,
    revision: "rev-3",
    title: "Onboarding Guide",
    path: "/Fixture/Onboarding Guide.pdf",
    typeLabel: "PDF",
    mime: "application/pdf",
    pages: 22,
    ownerId: "user-sakib",
    ownerName: "MH Sakib",
    acl: ["user-sakib"],
    source: "fixture",
    updatedAt: "2025-01-11",
    status: "ready",
    checksum: "99a42f018e73b61d004f81a62bc4910e",
    pageContents: [
      {
        page: 5,
        heading: "Week 1 Tool Access & Engineering Setup",
        highlightText:
          "New hires request GitHub, Google Workspace, and VPN access through the IT Service Desk portal on Day 1. Hardware tokens are issued at the Security desk within 24 hours.",
        body:
          "Day 1 Checklist:\n1. Activate corporate Google Workspace account\n2. Enable hardware 2FA key\n3. Request repository access via #it-helpdesk\n\nNew hires request GitHub, Google Workspace, and VPN access through the IT Service Desk portal on Day 1. Hardware tokens are issued at the Security desk within 24 hours.",
      },
    ],
  },
  {
    id: "doc-security-2025",
    sourceId: "src-drive-005",
    driveFileId: "1secPolicy2025",
    revision: "rev-5",
    title: "Security Policy 2025",
    path: "/Security/Security Policy 2025.pdf",
    typeLabel: "PDF",
    mime: "application/pdf",
    pages: 31,
    ownerId: "user-sakib",
    ownerName: "MH Sakib",
    acl: ["user-sakib"],
    source: "drive",
    updatedAt: "2025-04-21",
    status: "ready",
    checksum: "51c209de88b4a13f776c90123d4e89ab",
    pageContents: [
      {
        page: 14,
        heading: "Incident Response — Lost or Stolen Laptop",
        highlightText:
          "Report a lost or stolen laptop to IT Support and Security Operations within 1 hour. Security immediately issues a remote device wipe, revokes active OAuth and VPN tokens, and rotates local SSH keys.",
        body:
          "Mandatory Incident Steps for Lost Devices:\n1. Report a lost or stolen laptop to IT Support and Security Operations within 1 hour. Security immediately issues a remote device wipe, revokes active OAuth and VPN tokens, and rotates local SSH keys.\n2. File a local police report if theft occurred off-site and attach the case number to the incident ticket.\n3. Replacement hardware is provisioned after credential audit completion.",
      },
    ],
  },
  {
    id: "doc-offsite-notes",
    sourceId: "src-upload-006",
    driveFileId: null,
    revision: "rev-1",
    title: "Team Offsite Notes",
    path: "/Uploads/Team Offsite Notes.docx",
    typeLabel: "DOCX",
    mime: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    pages: 5,
    ownerId: "user-sakib",
    ownerName: "MH Sakib",
    acl: ["user-sakib"],
    source: "upload",
    updatedAt: "2025-05-06",
    status: "ready",
    checksum: "6b38910ae2c14b789a01f73c228019de",
    pageContents: [
      {
        page: 2,
        heading: "Q2 Priorities & Knowledge Base Goals",
        highlightText:
          "The team committed to consolidating policy PDFs, Google Docs, and spreadsheets into one permission-aware Company Brain index before Q3 onboarding.",
        body:
          "Key Takeaways from the Spring Offsite:\n• Reduce onboarding search time from 45 minutes to under 2 minutes.\n• The team committed to consolidating policy PDFs, Google Docs, and spreadsheets into one permission-aware Company Brain index before Q3 onboarding.",
      },
    ],
  },
  {
    id: "doc-scanned-invoices",
    sourceId: "src-upload-007",
    driveFileId: null,
    revision: "rev-1",
    title: "Scanned Invoice Batch",
    path: "/Uploads/Scanned Invoice Batch.pdf",
    typeLabel: "PDF scan",
    mime: "application/pdf",
    pages: 8,
    ownerId: "user-sakib",
    ownerName: "MH Sakib",
    acl: ["user-sakib"],
    source: "upload",
    updatedAt: "2025-05-09",
    status: "ready",
    checksum: "418e73a0c19d55e12b8a3f9045c67123",
    pageContents: [
      {
        page: 3,
        heading: "OCR Extracted Invoice #INV-2025-0419",
        highlightText:
          "CloudScale Hosting invoice #INV-2025-0419 for April compute clusters totals USD 3,420.00, net-30 payment terms.",
        body:
          "Vendor: CloudScale Hosting Ltd.\nInvoice #: INV-2025-0419\nCloudScale Hosting invoice #INV-2025-0419 for April compute clusters totals USD 3,420.00, net-30 payment terms.",
      },
    ],
  },
  {
    id: "doc-roadmap-deck",
    sourceId: "src-drive-008",
    driveFileId: "1deckRoadmap2025",
    revision: "rev-2",
    title: "Deck: Platform Roadmap",
    path: "/Product/Deck Platform Roadmap.pptx",
    typeLabel: "PPTX",
    mime: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    pages: 18,
    ownerId: "user-sakib",
    ownerName: "MH Sakib",
    acl: ["user-sakib"],
    source: "drive",
    updatedAt: "2025-05-12",
    status: "ready",
    checksum: "d09e123b7c4a8910ef3421bc9a870541",
    pageContents: [
      {
        page: 6,
        heading: "Slide 6 — Hybrid Retrieval & MCP Architecture",
        highlightText:
          "Q3 milestones include Docling OCR ingestion, Qdrant + PostgreSQL RRF hybrid search, and Model Context Protocol (MCP) tool calling for live workspace queries.",
        body:
          "Platform Architecture Milestones:\n• Phase 1: Document registry with SHA-256 deduplication\n• Phase 2: Q3 milestones include Docling OCR ingestion, Qdrant + PostgreSQL RRF hybrid search, and Model Context Protocol (MCP) tool calling for live workspace queries.",
      },
    ],
  },
  {
    id: "doc-alex-compensation",
    sourceId: "src-drive-009",
    driveFileId: "1alexPrivateComp2025",
    revision: "rev-1",
    title: "Executive Compensation 2025",
    path: "/Executive/Executive Compensation 2025.pdf",
    typeLabel: "PDF",
    mime: "application/pdf",
    pages: 6,
    ownerId: "user-alex",
    ownerName: "Alex Rivera",
    acl: ["user-alex"],
    source: "drive",
    updatedAt: "2025-05-10",
    status: "ready",
    checksum: "f30199a7b42c81de901234abcd567890",
    pageContents: [
      {
        page: 2,
        heading: "Confidential Executive Bonus Bands",
        highlightText:
          "Executive bonus bands for FY 2025 range from 18% to 30% of base salary subject to board approval.",
        body:
          "Strictly Confidential — Restricted to Executive Finance.\n\nExecutive bonus bands for FY 2025 range from 18% to 30% of base salary subject to board approval.",
      },
    ],
  },
];

export const INITIAL_MESSAGES: ChatMessage[] = [
  {
    id: "msg-user-1",
    role: "user",
    content: "What is the reimbursement limit for international travel?",
    createdAt: "09:41",
  },
  {
    id: "msg-assistant-1",
    role: "assistant",
    status: "grounded",
    content:
      "The limit is **USD 1,200 per trip** for international travel. A trip above this limit needs approval from your manager and the finance team before booking. Receipts are required within 14 days.",
    createdAt: "09:41",
    citations: [
      {
        id: "cit-1",
        index: 1,
        docId: "doc-travel-policy",
        docTitle: "Travel and Expense Policy",
        page: 4,
        snippet:
          "The reimbursement limit is USD 1,200 per trip for international travel. A trip above this limit needs pre-approval from your manager and the finance team before booking. Itemized receipts are required within 14 days of return.",
        highlightText:
          "The reimbursement limit is USD 1,200 per trip for international travel. A trip above this limit needs pre-approval from your manager and the finance team before booking. Itemized receipts are required within 14 days of return.",
        fullPageText:
          INITIAL_DOCUMENTS[0].pageContents[0].body,
        pageHeading: INITIAL_DOCUMENTS[0].pageContents[0].heading,
        source: "drive",
        totalPages: 12,
        ownerName: "MH Sakib",
      },
      {
        id: "cit-2",
        index: 2,
        docId: "doc-finance-matrix",
        docTitle: "Finance Approval Matrix",
        page: 2,
        snippet:
          "International trips exceeding USD 1,200 require dual sign-off from the reporting manager and Finance Operations before ticket issuance.",
        highlightText:
          "International trips exceeding USD 1,200 require dual sign-off from the reporting manager and Finance Operations before ticket issuance. Approved recurring vendors up to USD 15,000 require Department Head sign-off.",
        fullPageText:
          INITIAL_DOCUMENTS[1].pageContents[0].body,
        pageHeading: INITIAL_DOCUMENTS[1].pageContents[0].heading,
        source: "drive",
        totalPages: 3,
        ownerName: "MH Sakib",
      },
    ],
    retrievalMeta: {
      retrieval: "dense + keyword",
      fusion: "RRF, top 5",
      rerank: "on",
      chunksUsed: "3 of 5",
      permission: "owner only",
      latencySec: 1.4,
      tokens: 2140,
      sourcesUsed: ["drive", "upload", "fixture"],
    },
  },
];

export const INITIAL_OPERATION_LOGS: OperationLogEntry[] = [
  {
    id: "op-1",
    time: "09:41",
    question: "Reimbursement limit for international travel?",
    topDocument: "Travel and Expense Policy",
    citationsCount: 2,
    latencySec: 1.3,
    tokens: 2140,
    hitAt5: true,
    citationAccurate: true,
    refusalCorrect: true,
  },
  {
    id: "op-2",
    time: "09:38",
    question: "Who approved the Q3 vendor budget?",
    topDocument: "Q3 Vendor Review",
    citationsCount: 1,
    latencySec: 1.6,
    tokens: 2480,
    hitAt5: true,
    citationAccurate: true,
    refusalCorrect: true,
  },
  {
    id: "op-3",
    time: "09:35",
    question: "What is the parental leave policy in Japan?",
    topDocument: "—",
    citationsCount: 0,
    latencySec: 0.9,
    tokens: 610,
    hitAt5: false,
    citationAccurate: true,
    refusalCorrect: true,
  },
  {
    id: "op-4",
    time: "09:31",
    question: "Show the security incident steps for lost laptops",
    topDocument: "Security Policy 2025",
    citationsCount: 3,
    latencySec: 1.9,
    tokens: 2910,
    hitAt5: true,
    citationAccurate: true,
    refusalCorrect: true,
  },
  {
    id: "op-5",
    time: "09:28",
    question: "Which vendors are on the approved list?",
    topDocument: "Finance Approval Matrix",
    citationsCount: 1,
    latencySec: 1.2,
    tokens: 1720,
    hitAt5: true,
    citationAccurate: true,
    refusalCorrect: true,
  },
];

import { CloudUpload } from "lucide-react";

import WorkspacePlaceholder from "@/components/layout/WorkspacePlaceholder";

export default function UploadPage() {
  return (
    <WorkspacePlaceholder
      icon={CloudUpload}
      eyebrow="DOCUMENT INGESTION"
      title="Upload documents"
      description="Bring your knowledge into Company Brain through document ingestion."
      detailTitle="Add documents to your knowledge base"
      detailDescription="Manual file uploads, extraction through Docling, page-aware chunking and indexing will be integrated into this section."
    />
  );
}
import { Files } from "lucide-react";

import WorkspacePlaceholder from "@/components/layout/WorkspacePlaceholder";

export default function DocumentsPage() {
  return (
    <WorkspacePlaceholder
      icon={Files}
      eyebrow="DOCUMENT MANAGEMENT"
      title="Document registry"
      description="Manage and explore the documents indexed in your company knowledge base."
      detailTitle="Your document library"
      detailDescription="The live document registry will display real file metadata, ownership, indexing status, revisions and source information."
    />
  );
}
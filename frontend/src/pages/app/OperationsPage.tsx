import { Activity } from "lucide-react";

import WorkspacePlaceholder from "@/components/layout/WorkspacePlaceholder";

export default function OperationsPage() {
  return (
    <WorkspacePlaceholder
      icon={Activity}
      eyebrow="SYSTEM MONITORING"
      title="Operations dashboard"
      description="Monitor the health and performance of your company knowledge system."
      detailTitle="System operations and analytics"
      detailDescription="Live retrieval metrics, citation accuracy, API usage, latency and evaluation results will be displayed using actual application data."
    />
  );
}
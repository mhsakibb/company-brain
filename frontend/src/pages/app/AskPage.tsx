import { MessageSquareText } from "lucide-react";

import WorkspacePlaceholder from "@/components/layout/WorkspacePlaceholder";

export default function AskPage() {
  return (
    <WorkspacePlaceholder
      icon={MessageSquareText}
      eyebrow="AI KNOWLEDGE ASSISTANT"
      title="Ask your Company Brain"
      description="Ask questions across your company documents and get evidence-based answers with verifiable source citations."
      detailTitle="Your knowledge assistant"
      detailDescription="The conversational interface, hybrid retrieval and citation-backed answers will be implemented in the Ask module."
    />
  );
}
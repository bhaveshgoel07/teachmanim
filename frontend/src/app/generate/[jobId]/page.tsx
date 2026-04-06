"use client";

import { useParams, useSearchParams } from "next/navigation";
import { WorkflowStepper } from "@/components/generate/WorkflowStepper";

export default function JobPage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const jobId = params.jobId as string;
  const autoRun = searchParams.get("autorun");

  return (
    <div className="py-10 px-4">
      <WorkflowStepper jobId={jobId} autoRunStep={autoRun === "script" ? "script" : null} />
    </div>
  );
}

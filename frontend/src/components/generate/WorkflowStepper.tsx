"use client";

import { useEffect, useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { useJob, type Job, type StepOutput } from "@/hooks/useJob";
import { useWebSocket } from "@/hooks/useWebSocket";
import { getFileUrl } from "@/lib/api";

type StepKey = "script" | "code" | "render" | "audio" | "merge";

const STEPS: Array<{
  key: StepKey;
  label: string;
  desc: string;
  accent: string;
}> = [
  {
    key: "script",
    label: "Script",
    desc: "Plan the teaching flow and narration.",
    accent: "from-amber-300/30 to-orange-300/10",
  },
  {
    key: "code",
    label: "Code",
    desc: "Generate the Manim scene from the script.",
    accent: "from-sky-300/30 to-cyan-300/10",
  },
  {
    key: "render",
    label: "Render",
    desc: "Create a silent preview and decide if the visuals work.",
    accent: "from-fuchsia-300/30 to-pink-300/10",
  },
  {
    key: "audio",
    label: "Audio",
    desc: "Generate narration only after the render is approved.",
    accent: "from-emerald-300/30 to-teal-300/10",
  },
  {
    key: "merge",
    label: "Merge",
    desc: "Combine the approved preview and narration into the final video.",
    accent: "from-violet-300/30 to-indigo-300/10",
  },
];

function isStepKey(value?: string): value is StepKey {
  return STEPS.some((step) => step.key === value);
}

function isReviewableStatus(status: string) {
  return status === "completed" || status === "approved";
}

function latestOutput(job: Job, stepKey: StepKey): StepOutput | null {
  const outputs = job.step_outputs.filter((step) => step.step_name === stepKey);
  if (outputs.length === 0) return null;
  return outputs.sort((a, b) => b.attempt_number - a.attempt_number)[0];
}

function stepStatus(job: Job, stepKey: StepKey, runningStep: StepKey | null): string {
  if (runningStep === stepKey) return "running";
  const output = latestOutput(job, stepKey);
  return output?.status ?? "pending";
}

function isStepReady(job: Job, stepKey: StepKey, runningStep: StepKey | null): boolean {
  if (stepKey === "script") return true;
  if (stepKey === "audio") return stepStatus(job, "render", runningStep) === "approved";

  const currentIndex = STEPS.findIndex((step) => step.key === stepKey);
  const previousStep = STEPS[currentIndex - 1];
  if (!previousStep) return true;
  return isReviewableStatus(stepStatus(job, previousStep.key, runningStep));
}

function preferredStep(job: Job, runningStep: StepKey | null): StepKey {
  if (runningStep) return runningStep;

  const failed = STEPS.find((step) => stepStatus(job, step.key, runningStep) === "failed");
  if (failed) return failed.key;

  if (
    isReviewableStatus(stepStatus(job, "render", runningStep)) &&
    stepStatus(job, "audio", runningStep) === "pending"
  ) {
    return "render";
  }

  const nextReady = STEPS.find(
    (step) => stepStatus(job, step.key, runningStep) === "pending" && isStepReady(job, step.key, runningStep)
  );
  if (nextReady) return nextReady.key;

  if (job.status === "completed" || isReviewableStatus(stepStatus(job, "merge", runningStep))) {
    return "merge";
  }

  const latestComplete = [...STEPS]
    .reverse()
    .find((step) => isReviewableStatus(stepStatus(job, step.key, runningStep)));
  return latestComplete?.key ?? "script";
}

function parseScript(content?: string) {
  if (!content) return null;
  try {
    return JSON.parse(content) as {
      concept_plan?: unknown;
      narration?: string;
    };
  } catch {
    return null;
  }
}

function parseMetadata(metadata?: string) {
  if (!metadata) return {};
  try {
    return JSON.parse(metadata) as Record<string, unknown>;
  } catch {
    return {};
  }
}

function getJobRelativePath(jobId: string, filePath?: string | null) {
  if (!filePath) return null;
  const normalized = filePath.replaceAll("\\", "/");
  const marker = `/${jobId}/`;
  const markerIndex = normalized.lastIndexOf(marker);
  if (markerIndex >= 0) {
    return normalized.slice(markerIndex + marker.length);
  }
  const filename = normalized.split("/").pop();
  return filename ?? null;
}

function workflowStatusClasses(status: string) {
  if (status === "approved") return "border-emerald-400/30 bg-emerald-400/10 text-emerald-100";
  if (status === "completed") return "border-amber-300/30 bg-amber-300/10 text-amber-100";
  if (status === "running") return "border-sky-300/30 bg-sky-300/10 text-sky-100";
  if (status === "failed") return "border-rose-400/30 bg-rose-400/10 text-rose-100";
  return "border-white/10 bg-white/5 text-slate-300";
}

function panelStatusClasses(status: string) {
  if (status === "approved") return "border-emerald-200 bg-emerald-50 text-emerald-700";
  if (status === "completed") return "border-amber-200 bg-amber-50 text-amber-700";
  if (status === "running") return "border-sky-200 bg-sky-50 text-sky-700";
  if (status === "failed") return "border-rose-200 bg-rose-50 text-rose-700";
  return "border-slate-200 bg-slate-50 text-slate-600";
}

function jobStatusClasses(status: string) {
  if (status === "completed") return "border-emerald-400/30 bg-emerald-400/10 text-emerald-100";
  if (status === "running") return "border-sky-400/30 bg-sky-400/10 text-sky-100";
  if (status === "paused") return "border-amber-400/30 bg-amber-400/10 text-amber-100";
  if (status === "failed") return "border-rose-400/30 bg-rose-400/10 text-rose-100";
  return "border-white/10 bg-white/5 text-slate-300";
}

function formatSeconds(value: unknown) {
  return typeof value === "number" ? `${value.toFixed(1)}s` : "Unknown";
}

export function WorkflowStepper({
  jobId,
  autoRunStep = null,
}: {
  jobId: string;
  autoRunStep?: StepKey | null;
}) {
  const { job, error, fetchJob, runStep, approveStep, regenerateStep, loading } = useJob();
  const { events, connected } = useWebSocket(jobId);
  const [selectedStep, setSelectedStep] = useState<StepKey | null>(autoRunStep);
  const [runningStep, setRunningStep] = useState<StepKey | null>(null);
  const [busyStep, setBusyStep] = useState<StepKey | null>(null);
  const [feedbackByStep, setFeedbackByStep] = useState<Partial<Record<StepKey, string>>>({});
  const [progress, setProgress] = useState<Partial<Record<StepKey, { pct: number; msg: string }>>>({});
  const autoRunStartedRef = useRef<string | null>(null);

  useEffect(() => {
    fetchJob(jobId);
  }, [fetchJob, jobId]);

  useEffect(() => {
    const lastEvent = events[events.length - 1];
    if (!lastEvent) return;
    const eventStep = isStepKey(lastEvent.step) ? lastEvent.step : null;

    if (lastEvent.event === "step_started" && eventStep) {
      setRunningStep(eventStep);
      fetchJob(jobId);
    }

    if (lastEvent.event === "progress" && eventStep) {
      setRunningStep(eventStep);
      setProgress((current) => ({
        ...current,
        [eventStep]: {
          pct: lastEvent.progress ?? 0,
          msg: lastEvent.message ?? "Working...",
        },
      }));
    }

    if (
      ["awaiting_review", "step_failed", "job_completed", "step_approved"].includes(lastEvent.event)
    ) {
      if (eventStep) {
        setProgress((current) => {
          const next = { ...current };
          delete next[eventStep];
          return next;
        });
      }
      setRunningStep(null);
      fetchJob(jobId);
    }
  }, [events, fetchJob, jobId]);

  useEffect(() => {
    if (!job) return;
    setSelectedStep((current) => current ?? autoRunStep ?? preferredStep(job, runningStep));
  }, [autoRunStep, job, runningStep]);

  async function doStep(step: StepKey, action: () => Promise<unknown>) {
    setBusyStep(step);
    try {
      await action();
    } finally {
      setBusyStep(null);
    }
  }

  function setFeedback(step: StepKey, value: string) {
    setFeedbackByStep((current) => ({ ...current, [step]: value }));
  }

  function clearFeedback(step: StepKey) {
    setFeedbackByStep((current) => ({ ...current, [step]: "" }));
  }

  useEffect(() => {
    if (!job || autoRunStep !== "script") return;
    if (autoRunStartedRef.current === job.id) return;
    if (runningStep || busyStep || loading) return;
    if (latestOutput(job, "script")) {
      autoRunStartedRef.current = job.id;
      return;
    }

    autoRunStartedRef.current = job.id;
    setBusyStep("script");
    void runStep(jobId, "script").finally(() => {
      setBusyStep((current) => (current === "script" ? null : current));
    });
  }, [autoRunStep, busyStep, job, jobId, loading, runStep, runningStep]);

  if (!job) {
    return (
      <div className="mx-auto max-w-5xl">
        <Card className="border-white/10 bg-slate-950 text-slate-100">
          <CardContent className="py-16 text-center text-sm text-slate-300">
            Loading workflow...
          </CardContent>
        </Card>
      </div>
    );
  }

  const currentStep = STEPS.find((step) => step.key === selectedStep) ?? STEPS[0];
  const currentStatus = stepStatus(job, currentStep.key, runningStep);
  const currentOutput = latestOutput(job, currentStep.key);
  const currentFeedback = feedbackByStep[currentStep.key] ?? "";
  const currentProgress = progress[currentStep.key];
  const currentStepReady = isStepReady(job, currentStep.key, runningStep);
  const stepMeta = parseMetadata(currentOutput?.metadata_json);
  const scriptData = parseScript(latestOutput(job, "script")?.text_content);
  const renderPath = getJobRelativePath(jobId, latestOutput(job, "render")?.file_path);
  const renderUrl = renderPath ? getFileUrl(jobId, renderPath) : null;
  const audioPath = getJobRelativePath(jobId, latestOutput(job, "audio")?.file_path);
  const audioUrl = audioPath ? getFileUrl(jobId, audioPath) : null;
  const finalFileName = job.final_video_path?.split("/").pop();
  const finalVideoUrl = finalFileName
    ? `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/outputs/${finalFileName}`
    : null;
  const nextStep = STEPS[STEPS.findIndex((step) => step.key === currentStep.key) + 1] ?? null;
  const actionsDisabled = Boolean(busyStep || runningStep || loading);

  async function handleRun(step: StepKey) {
    await doStep(step, async () => {
      await runStep(jobId, step);
    });
    clearFeedback(step);
  }

  async function handleRegenerate(step: StepKey) {
    await doStep(step, async () => {
      await regenerateStep(jobId, step, feedbackByStep[step] || undefined);
    });
    clearFeedback(step);
  }

  async function handleRenderNeedsWork() {
    await doStep("code", async () => {
      await regenerateStep(jobId, "code", feedbackByStep.render || undefined);
    });
    clearFeedback("render");
  }

  async function handleRenderApproved() {
    setSelectedStep("audio");
    await doStep("render", async () => {
      await approveStep(jobId, "render");
      await runStep(jobId, "audio");
    });
    clearFeedback("render");
  }

  async function handleRenderAgain() {
    await doStep("render", async () => {
      await regenerateStep(jobId, "render");
    });
  }

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <Card className="overflow-hidden border-white/10 bg-[linear-gradient(135deg,#020617_0%,#111827_60%,#1e293b_100%)] text-slate-100 shadow-2xl shadow-slate-950/20">
        <CardHeader className="gap-5 border-b border-white/10 pb-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-3">
              <div className="inline-flex rounded-full border border-amber-300/25 bg-amber-300/10 px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-amber-100">
                Offline generation workflow
              </div>
              <div>
                <CardTitle className="text-3xl font-semibold tracking-tight">{job.topic}</CardTitle>
                <p className="mt-2 text-sm text-slate-300">
                  Audience: {job.target_audience.replaceAll("_", " ")} | Duration: {job.duration_minutes} min | Quality: {job.quality}
                </p>
              </div>
            </div>
            <div className="flex flex-wrap gap-3">
              <Badge variant="outline" className={jobStatusClasses(job.status)}>
                {job.status}
              </Badge>
              <Badge
                variant="outline"
                className={connected ? "border-emerald-400/30 bg-emerald-400/10 text-emerald-100" : "border-white/10 bg-white/5 text-slate-300"}
              >
                {connected ? "Live sync connected" : "Live sync reconnecting"}
              </Badge>
            </div>
          </div>

          <div className="grid gap-3 lg:grid-cols-5">
            {STEPS.map((step, index) => {
              const status = stepStatus(job, step.key, runningStep);
              const output = latestOutput(job, step.key);
              const active = selectedStep === step.key;
              const ready = isStepReady(job, step.key, runningStep);
              return (
                <button
                  key={step.key}
                  type="button"
                  onClick={() => setSelectedStep(step.key)}
                  className={`group rounded-[1.5rem] border p-4 text-left transition-all ${
                    active
                      ? "border-white/25 bg-white/12 shadow-lg shadow-slate-950/20"
                      : "border-white/10 bg-white/5 hover:border-white/20 hover:bg-white/8"
                  }`}
                >
                  <div className="mb-3 flex items-center justify-between">
                    <div className="flex h-9 w-9 items-center justify-center rounded-2xl bg-white/10 text-sm font-semibold text-white">
                      {index + 1}
                    </div>
                    <span className={`rounded-full border px-2.5 py-1 text-[11px] font-medium uppercase tracking-[0.14em] ${workflowStatusClasses(status)}`}>
                      {status}
                    </span>
                  </div>
                  <div className={`rounded-[1.2rem] border border-white/10 bg-gradient-to-br p-3 ${step.accent}`}>
                    <div className="text-sm font-semibold text-white">{step.label}</div>
                    <div className="mt-1 text-xs leading-5 text-slate-300">{step.desc}</div>
                  </div>
                  <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
                    <span>
                      {status === "approved"
                        ? "Approved"
                        : status === "completed"
                          ? "Ready for review"
                          : status === "running"
                            ? "In progress..."
                            : status === "failed"
                              ? "Needs attention"
                              : ready
                                ? "Ready to run"
                                : "Waiting on previous step"}
                    </span>
                    {output && output.attempt_number > 1 && <span>Attempt {output.attempt_number}</span>}
                  </div>
                </button>
              );
            })}
          </div>
        </CardHeader>
      </Card>

      <div className="grid gap-6 xl:grid-cols-[320px_minmax(0,1fr)]">
        <Card className="border-slate-200 bg-white shadow-sm">
          <CardHeader>
            <CardTitle className="text-lg">Workflow Notes</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-sm text-slate-600">
            <div className="rounded-3xl border border-slate-200 bg-slate-50 p-4">
              The panel stays on the step you just ran so you can review the output before moving on.
            </div>
            <div className="rounded-3xl border border-slate-200 bg-slate-50 p-4">
              Create a topic and the script starts automatically, then you can iterate with feedback in the same place.
            </div>
            <div className="rounded-3xl border border-slate-200 bg-slate-50 p-4">
              Audio stays locked until the render is explicitly approved, so bad visuals do not flow forward.
            </div>
            {error && (
              <div className="rounded-3xl border border-rose-200 bg-rose-50 p-4 text-rose-700">
                {error}
              </div>
            )}
          </CardContent>
        </Card>

        <div key={currentStep.key} className="animate-in fade-in slide-in-from-bottom-4 duration-500">
          <Card className="overflow-hidden border-slate-200 bg-white shadow-sm">
            <CardHeader className="border-b border-slate-100 bg-slate-50/80">
              <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                <div>
                  <div className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">
                    Step {STEPS.findIndex((step) => step.key === currentStep.key) + 1}
                  </div>
                  <CardTitle className="mt-2 text-2xl">{currentStep.label}</CardTitle>
                  <p className="mt-2 text-sm text-slate-500">{currentStep.desc}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Badge variant="outline" className={panelStatusClasses(currentStatus)}>
                    {currentStatus}
                  </Badge>
                  {currentOutput && currentOutput.attempt_number > 1 && (
                    <Badge variant="outline" className="border-slate-200 bg-white text-slate-600">
                      Attempt {currentOutput.attempt_number}
                    </Badge>
                  )}
                </div>
              </div>
            </CardHeader>

            <CardContent className="space-y-6 p-6">
              {currentStatus === "running" && currentProgress && (
                <div className="rounded-[1.5rem] border border-sky-200 bg-sky-50 p-4">
                  <div className="mb-3 flex items-center justify-between text-sm text-sky-800">
                    <span>{currentProgress.msg}</span>
                    <span>{Math.round(currentProgress.pct * 100)}%</span>
                  </div>
                  <div className="h-2 rounded-full bg-sky-100">
                    <div
                      className="h-2 rounded-full bg-sky-500 transition-all"
                      style={{ width: `${Math.max(5, currentProgress.pct * 100)}%` }}
                    />
                  </div>
                </div>
              )}

              {currentStep.key === "script" && (
                <div className="grid gap-4 lg:grid-cols-2">
                  <div className="rounded-[1.5rem] border border-slate-200 bg-slate-50 p-4">
                    <div className="mb-2 text-sm font-semibold text-slate-900">Concept plan</div>
                    {currentOutput?.text_content ? (
                      <pre className="max-h-80 overflow-auto whitespace-pre-wrap text-xs leading-6 text-slate-700">
                        {scriptData?.concept_plan
                          ? typeof scriptData.concept_plan === "string"
                            ? scriptData.concept_plan
                            : JSON.stringify(scriptData.concept_plan, null, 2)
                          : currentOutput.text_content}
                      </pre>
                    ) : (
                      <p className="text-sm text-slate-500">No script generated yet.</p>
                    )}
                  </div>
                  <div className="rounded-[1.5rem] border border-slate-200 bg-slate-50 p-4">
                    <div className="mb-2 text-sm font-semibold text-slate-900">Narration draft</div>
                    {scriptData?.narration ? (
                      <div className="max-h-80 overflow-auto whitespace-pre-wrap text-sm leading-7 text-slate-700">
                        {scriptData.narration}
                      </div>
                    ) : (
                      <p className="text-sm text-slate-500">No narration generated yet.</p>
                    )}
                  </div>
                </div>
              )}

              {currentStep.key === "code" && (
                <div className="rounded-[1.5rem] border border-slate-200 bg-slate-950 p-4">
                  <div className="mb-3 text-sm font-semibold text-slate-100">Generated Manim code</div>
                  {currentOutput?.text_content ? (
                    <pre className="max-h-[34rem] overflow-auto whitespace-pre-wrap font-mono text-xs leading-6 text-slate-200">
                      {currentOutput.text_content}
                    </pre>
                  ) : (
                    <p className="text-sm text-slate-400">No code generated yet.</p>
                  )}
                </div>
              )}

              {currentStep.key === "render" && (
                <div className="space-y-4">
                  <div className="rounded-[1.5rem] border border-slate-200 bg-slate-50 p-4">
                    <div className="mb-3 flex flex-wrap items-center gap-3 text-sm text-slate-600">
                      <span>Target duration: {job.duration_minutes * 60}s</span>
                      <span>Rendered duration: {formatSeconds(stepMeta.duration_seconds)}</span>
                      {typeof stepMeta.warning === "string" && (
                        <span className="rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-amber-700">
                          {stepMeta.warning}
                        </span>
                      )}
                    </div>
                    {renderUrl ? (
                      <video controls playsInline className="max-h-[32rem] w-full rounded-[1.25rem] bg-slate-950" src={renderUrl} />
                    ) : (
                      <p className="text-sm text-slate-500">Render preview will appear here after generation.</p>
                    )}
                  </div>
                </div>
              )}

              {currentStep.key === "audio" && (
                <div className="space-y-4">
                  <div className="rounded-[1.5rem] border border-slate-200 bg-slate-50 p-4">
                    <div className="mb-3 flex flex-wrap items-center gap-3 text-sm text-slate-600">
                      <span>Voice: {typeof stepMeta.voice === "string" ? stepMeta.voice : "default"}</span>
                      <span>Duration: {formatSeconds(stepMeta.duration_seconds)}</span>
                      <span>Provider: {typeof stepMeta.provider === "string" ? stepMeta.provider : "unknown"}</span>
                    </div>
                    {audioUrl ? (
                      <audio controls preload="auto" className="w-full" src={audioUrl} />
                    ) : (
                      <p className="text-sm text-slate-500">Audio will appear here after generation.</p>
                    )}
                  </div>
                  {scriptData?.narration && (
                    <div className="rounded-[1.5rem] border border-slate-200 bg-white p-4">
                      <div className="mb-2 text-sm font-semibold text-slate-900">Narration used for TTS</div>
                      <div className="whitespace-pre-wrap text-sm leading-7 text-slate-700">
                        {currentOutput?.text_content || scriptData.narration}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {currentStep.key === "merge" && (
                <div className="space-y-4">
                  <div className="rounded-[1.5rem] border border-slate-200 bg-slate-50 p-4">
                    {finalVideoUrl ? (
                      <video controls playsInline className="max-h-[32rem] w-full rounded-[1.25rem] bg-slate-950" src={finalVideoUrl} />
                    ) : (
                      <p className="text-sm text-slate-500">The final merged video will appear here.</p>
                    )}
                  </div>
                  {finalVideoUrl && (
                    <a
                      href={finalVideoUrl}
                      download
                      className="inline-flex rounded-full border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
                    >
                      Download final video
                    </a>
                  )}
                </div>
              )}

              {currentOutput?.status === "failed" && currentOutput.text_content && (
                <div className="rounded-[1.5rem] border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
                  {currentOutput.text_content}
                </div>
              )}

              {currentStep.key !== "merge" && (
                <div className="rounded-[1.75rem] border border-slate-200 bg-slate-50 p-4">
                  <div className="mb-3 flex items-center justify-between gap-3">
                    <div>
                      <div className="text-sm font-semibold text-slate-900">Feedback</div>
                      <div className="text-xs text-slate-500">
                        Describe what should improve before regenerating this stage.
                      </div>
                    </div>
                    {nextStep && isStepReady(job, nextStep.key, runningStep) && isReviewableStatus(currentStatus) && (
                      <button
                        type="button"
                        className="text-xs font-medium text-slate-500 underline-offset-4 hover:text-slate-700 hover:underline"
                        onClick={() => setSelectedStep(nextStep.key)}
                      >
                        Open {nextStep.label}
                      </button>
                    )}
                  </div>
                  <Textarea
                    value={currentFeedback}
                    onChange={(event) => setFeedback(currentStep.key, event.target.value)}
                    placeholder="Example: Make the geometry cleaner, slow down the explanation, show the substitution step more clearly..."
                    rows={4}
                    className="bg-white"
                  />
                </div>
              )}

              <div className="flex flex-wrap gap-3">
                {currentStep.key === "script" && currentStatus === "pending" && currentStepReady && (
                  <Button onClick={() => handleRun("script")} disabled={actionsDisabled}>
                    Generate script
                  </Button>
                )}

                {currentStep.key === "script" && currentStatus === "failed" && (
                  <Button onClick={() => handleRegenerate("script")} disabled={actionsDisabled}>
                    Retry script
                  </Button>
                )}

                {currentStep.key === "script" && isReviewableStatus(currentStatus) && (
                  <>
                    <Button
                      variant="outline"
                      onClick={() => handleRegenerate("script")}
                      disabled={actionsDisabled}
                    >
                      {currentFeedback.trim() ? "Regenerate with feedback" : "Regenerate script"}
                    </Button>
                    <Button
                      onClick={async () => {
                        setSelectedStep("code");
                        if (stepStatus(job, "code", runningStep) === "pending") {
                          await handleRun("code");
                        }
                      }}
                      disabled={actionsDisabled}
                    >
                      Approve &amp; generate code
                    </Button>
                  </>
                )}

                {currentStep.key === "code" && currentStatus === "pending" && currentStepReady && (
                  <Button onClick={() => handleRun("code")} disabled={actionsDisabled}>
                    Generate Manim code
                  </Button>
                )}

                {currentStep.key === "code" && currentStatus === "failed" && (
                  <Button onClick={() => handleRegenerate("code")} disabled={actionsDisabled}>
                    Retry code generation
                  </Button>
                )}

                {currentStep.key === "code" && isReviewableStatus(currentStatus) && (
                  <>
                    <Button
                      variant="outline"
                      onClick={() => handleRegenerate("code")}
                      disabled={actionsDisabled}
                    >
                      {currentFeedback.trim() ? "Regenerate with feedback" : "Regenerate code"}
                    </Button>
                    <Button
                      onClick={async () => {
                        setSelectedStep("render");
                        if (stepStatus(job, "render", runningStep) === "pending") {
                          await handleRun("render");
                        }
                      }}
                      disabled={actionsDisabled}
                    >
                      Approve &amp; render preview
                    </Button>
                  </>
                )}

                {currentStep.key === "render" && currentStatus === "pending" && currentStepReady && (
                  <Button onClick={() => handleRun("render")} disabled={actionsDisabled}>
                    Render preview video
                  </Button>
                )}

                {currentStep.key === "render" && currentStatus === "failed" && (
                  <Button onClick={() => handleRenderAgain()} disabled={actionsDisabled}>
                    Retry render
                  </Button>
                )}

                {currentStep.key === "render" && currentStatus === "completed" && (
                  <>
                    <Button onClick={() => handleRenderApproved()} disabled={actionsDisabled}>
                      Approve &amp; generate audio
                    </Button>
                    <Button variant="outline" onClick={() => handleRenderNeedsWork()} disabled={actionsDisabled}>
                      {feedbackByStep.render?.trim() ? "Send feedback & regenerate code" : "Needs code changes"}
                    </Button>
                    <Button variant="outline" onClick={() => handleRenderAgain()} disabled={actionsDisabled}>
                      Re-render current code
                    </Button>
                  </>
                )}

                {currentStep.key === "render" && currentStatus === "approved" && (
                  <>
                    <Button
                      onClick={async () => {
                        setSelectedStep("audio");
                        if (stepStatus(job, "audio", runningStep) === "pending") {
                          await handleRun("audio");
                        }
                      }}
                      disabled={actionsDisabled}
                    >
                      Continue to audio
                    </Button>
                    <Button variant="outline" onClick={() => handleRenderNeedsWork()} disabled={actionsDisabled}>
                      Go back &amp; revise code
                    </Button>
                    <Button variant="outline" onClick={() => handleRenderAgain()} disabled={actionsDisabled}>
                      Re-render current code
                    </Button>
                  </>
                )}

                {currentStep.key === "audio" && currentStatus === "pending" && currentStepReady && (
                  <Button onClick={() => handleRun("audio")} disabled={actionsDisabled}>
                    Generate audio
                  </Button>
                )}

                {currentStep.key === "audio" && currentStatus === "failed" && (
                  <Button onClick={() => handleRegenerate("audio")} disabled={actionsDisabled}>
                    Retry audio
                  </Button>
                )}

                {currentStep.key === "audio" && isReviewableStatus(currentStatus) && (
                  <>
                    <Button
                      onClick={async () => {
                        setSelectedStep("merge");
                        await handleRun("merge");
                      }}
                      disabled={actionsDisabled}
                    >
                      Approve &amp; create final video
                    </Button>
                    <Button
                      variant="outline"
                      onClick={() => handleRegenerate("audio")}
                      disabled={actionsDisabled}
                    >
                      {currentFeedback.trim() ? "Regenerate with feedback" : "Regenerate audio"}
                    </Button>
                  </>
                )}

                {currentStep.key === "merge" && currentStatus === "pending" && currentStepReady && (
                  <Button onClick={() => handleRun("merge")} disabled={actionsDisabled}>
                    Merge audio and video
                  </Button>
                )}

                {currentStep.key === "merge" && currentStatus === "failed" && (
                  <Button onClick={() => handleRegenerate("merge")} disabled={actionsDisabled}>
                    Retry merge
                  </Button>
                )}
              </div>

              {!currentStepReady && currentStep.key !== "script" && (
                <div className="text-sm text-slate-500">
                  Complete the previous step before running this one.
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

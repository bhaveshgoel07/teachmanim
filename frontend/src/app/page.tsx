"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function LandingPage() {
  return (
    <div className="overflow-hidden">
      <section className="relative border-b border-white/10 bg-[radial-gradient(circle_at_top,rgba(251,191,36,0.18),transparent_35%),linear-gradient(180deg,#020617_0%,#0f172a_45%,#111827_100%)] px-4 py-24 text-slate-100">
        <div className="mx-auto grid max-w-6xl gap-12 lg:grid-cols-[1.2fr_0.8fr] lg:items-center">
          <div className="animate-in fade-in slide-in-from-bottom-6 duration-700">
            <div className="mb-4 inline-flex rounded-full border border-amber-300/30 bg-amber-300/10 px-4 py-1 text-xs font-semibold uppercase tracking-[0.2em] text-amber-100">
              Offline AI animation workflow
            </div>
            <h1 className="max-w-3xl text-5xl font-semibold tracking-tight text-balance sm:text-6xl">
              Generate explanation videos with a workflow you can actually review.
            </h1>
            <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
              Build Manim-based topic explainers and maths solution videos step by step:
              script, code, preview render, approval, audio, and final merge. No login,
              no hidden prompts, and every generation step stays editable.
            </p>
            <div className="mt-10 flex flex-col gap-4 sm:flex-row">
              <Link href="/generate">
                <Button size="lg" className="bg-amber-400 text-slate-950 hover:bg-amber-300">
                  Start New Workflow
                </Button>
              </Link>
              <Link href="/dashboard">
                <Button size="lg" variant="outline" className="border-white/15 bg-white/5 text-slate-100 hover:bg-white/10">
                  Open Workflow History
                </Button>
              </Link>
            </div>
          </div>

          <div className="animate-in fade-in slide-in-from-right-8 duration-700">
            <div className="rounded-[2rem] border border-white/10 bg-white/5 p-5 shadow-2xl shadow-slate-950/30 backdrop-blur">
              <div className="rounded-[1.5rem] border border-white/10 bg-slate-950/70 p-5">
                <div className="mb-5 flex items-center justify-between text-xs uppercase tracking-[0.18em] text-slate-400">
                  <span>Current workflow</span>
                  <span>mouse-driven review</span>
                </div>
                <div className="space-y-3">
                  <WorkflowPreview title="Script generated" status="done" />
                  <WorkflowPreview title="Manim code generated" status="done" />
                  <WorkflowPreview title="Video preview review" status="active" />
                  <WorkflowPreview title="Audio generation" status="next" />
                  <WorkflowPreview title="Final merge" status="next" />
                </div>
                <div className="mt-6 rounded-3xl border border-amber-300/20 bg-amber-300/10 p-4 text-sm text-amber-50">
                  When the preview looks wrong, jump back, add feedback, regenerate code,
                  and render again before committing to audio.
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-6 px-4 py-16 md:grid-cols-3">
        <Feature
          title="Render Before Audio"
          desc="Approve the visual result first so bad video iterations never waste time on narration."
        />
        <Feature
          title="Editable Prompt Files"
          desc="Script and code prompts live in markdown files so you can tune the agents without digging through Python."
        />
        <Feature
          title="Step Feedback Loop"
          desc="Each stage accepts text feedback and the UI keeps the next actionable step in focus."
        />
      </section>
    </div>
  );
}

function Feature({ title, desc }: { title: string; desc: string }) {
  return (
    <div className="rounded-[1.75rem] border border-slate-200 bg-white p-6 shadow-sm">
      <h3 className="mb-2 text-lg font-semibold text-slate-950">{title}</h3>
      <p className="text-sm leading-6 text-slate-600">{desc}</p>
    </div>
  );
}

function WorkflowPreview({
  title,
  status,
}: {
  title: string;
  status: "done" | "active" | "next";
}) {
  const styles =
    status === "done"
      ? "border-emerald-400/20 bg-emerald-400/10 text-emerald-100"
      : status === "active"
        ? "border-amber-300/30 bg-amber-300/10 text-amber-50"
        : "border-white/10 bg-white/5 text-slate-300";

  return (
    <div className={`rounded-3xl border px-4 py-3 transition-all ${styles}`}>
      <div className="text-sm font-medium">{title}</div>
    </div>
  );
}

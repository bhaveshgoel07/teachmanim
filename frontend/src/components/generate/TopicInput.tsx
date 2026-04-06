"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useJob } from "@/hooks/useJob";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const AUDIENCES = ["elementary", "middle_school", "high_school", "college", "general"];
const QUALITIES = ["low", "medium", "high"];

const EXAMPLES = [
  "Pythagorean Theorem",
  "Newton's Laws of Motion",
  "Binary Numbers",
  "Photosynthesis",
  "Quadratic Formula",
  "Circle Area Derivation",
];

export function TopicInput() {
  const router = useRouter();
  const { createJob, loading, error } = useJob();
  const [topic, setTopic] = useState("");
  const [audience, setAudience] = useState("general");
  const [duration, setDuration] = useState(2);
  const [quality, setQuality] = useState("medium");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const job = await createJob(topic, audience, duration, quality);
    if (job) router.push(`/generate/${job.id}?autorun=script`);
  };

  return (
    <Card className="mx-auto w-full max-w-4xl overflow-hidden border-white/10 bg-[linear-gradient(135deg,#020617_0%,#0f172a_60%,#172554_100%)] text-slate-100 shadow-2xl shadow-slate-950/20">
      <CardHeader className="border-b border-white/10 pb-8">
        <div className="inline-flex w-fit rounded-full border border-amber-300/25 bg-amber-300/10 px-3 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-amber-100">
          Offline creation
        </div>
        <CardTitle className="mt-4 text-3xl">Create a new generation workflow</CardTitle>
        <CardDescription>
          Build the lesson script, generate Manim code, preview the silent render,
          approve the visuals, then create audio and the final video.
        </CardDescription>
      </CardHeader>
      <form onSubmit={handleSubmit}>
        <CardContent className="grid gap-8 p-6 lg:grid-cols-[1.2fr_0.8fr]">
          <div className="space-y-6">
            {error && <p className="text-sm text-rose-300">{error}</p>}

            <div className="space-y-2">
              <Label htmlFor="topic" className="text-slate-100">Topic or problem</Label>
              <Input
                id="topic"
                placeholder="e.g., Prove the quadratic formula by completing the square"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                required
                className="border-white/10 bg-white/5 text-slate-100 placeholder:text-slate-400"
              />
              <div className="mt-3 flex flex-wrap gap-2">
                {EXAMPLES.map((ex) => (
                  <button
                    key={ex}
                    type="button"
                    onClick={() => setTopic(ex)}
                    className="rounded-full border border-white/10 bg-white/5 px-3 py-1.5 text-xs text-slate-200 transition hover:border-white/20 hover:bg-white/10"
                  >
                    {ex}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <div className="space-y-2">
                <Label htmlFor="audience" className="text-slate-100">Audience</Label>
                <select
                  id="audience"
                  value={audience}
                  onChange={(e) => setAudience(e.target.value)}
                  className="flex h-10 w-full rounded-xl border border-white/10 bg-white/5 px-3 py-1 text-sm text-slate-100"
                >
                  {AUDIENCES.map((a) => (
                    <option key={a} value={a} className="text-slate-950">
                      {a.replace("_", " ")}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="duration" className="text-slate-100">Duration (min)</Label>
                <Input
                  id="duration"
                  type="number"
                  min={0.5}
                  max={10}
                  step={0.5}
                  value={duration}
                  onChange={(e) => setDuration(Number(e.target.value))}
                  className="border-white/10 bg-white/5 text-slate-100"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="quality" className="text-slate-100">Quality</Label>
                <select
                  id="quality"
                  value={quality}
                  onChange={(e) => setQuality(e.target.value)}
                  className="flex h-10 w-full rounded-xl border border-white/10 bg-white/5 px-3 py-1 text-sm text-slate-100"
                >
                  {QUALITIES.map((q) => (
                    <option key={q} value={q} className="text-slate-950">
                      {q}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <Button type="submit" className="w-full bg-amber-400 text-slate-950 hover:bg-amber-300" disabled={loading || !topic}>
              {loading ? "Creating workflow..." : "Start workflow"}
            </Button>
          </div>

          <div className="space-y-4 rounded-[1.75rem] border border-white/10 bg-white/5 p-5">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">
              Workflow sequence
            </div>
            <div className="space-y-3">
              {[
                "1. Script and lesson plan",
                "2. Manim code generation",
                "3. Silent render preview",
                "4. Human approval or feedback",
                "5. Audio generation",
                "6. Final merge",
              ].map((item) => (
                <div key={item} className="rounded-2xl border border-white/10 bg-slate-950/40 px-4 py-3 text-sm text-slate-200">
                  {item}
                </div>
              ))}
            </div>
            <div className="rounded-2xl border border-amber-300/20 bg-amber-300/10 p-4 text-sm text-amber-50">
              Prompts now live in editable markdown files, so you can tune the generation behavior outside the code.
            </div>
          </div>
        </CardContent>
      </form>
    </Card>
  );
}

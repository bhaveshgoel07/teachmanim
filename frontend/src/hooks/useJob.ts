"use client";

import { useCallback, useState } from "react";
import { apiFetch } from "@/lib/api";

export interface StepOutput {
  id: number;
  step_name: string;
  status: string;
  text_content?: string;
  file_path?: string;
  metadata_json?: string;
  attempt_number: number;
  created_at: string;
}

export interface Job {
  id: string;
  topic: string;
  target_audience: string;
  duration_minutes: number;
  quality: string;
  status: string;
  current_step?: string;
  error_message?: string;
  final_video_path?: string;
  created_at: string;
  updated_at: string;
  step_outputs: StepOutput[];
}

export function useJob() {
  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchJob = useCallback(async (jobId: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<Job>(`/api/jobs/${jobId}`);
      setJob(data);
      return data;
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to fetch job");
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const createJob = useCallback(
    async (topic: string, audience: string, duration: number, quality: string) => {
      setLoading(true);
      setError(null);
      try {
        const data = await apiFetch<Job>("/api/jobs", {
          method: "POST",
          body: JSON.stringify({
            topic,
            target_audience: audience,
            duration_minutes: duration,
            quality,
          }),
        });
        setJob(data);
        return data;
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : "Failed to create job");
        return null;
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const runStep = useCallback(
    async (jobId: string, stepName: string) => {
      try {
        await apiFetch(`/api/jobs/${jobId}/steps/${stepName}/run`, { method: "POST" });
        return await fetchJob(jobId);
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : "Failed to run step");
        return null;
      }
    },
    [fetchJob]
  );

  const approveStep = useCallback(
    async (jobId: string, stepName: string) => {
      try {
        await apiFetch(`/api/jobs/${jobId}/steps/${stepName}/approve`, { method: "POST" });
        return await fetchJob(jobId);
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : "Failed to approve step");
        return null;
      }
    },
    [fetchJob]
  );

  const regenerateStep = useCallback(
    async (jobId: string, stepName: string, feedback?: string, editedContent?: string) => {
      try {
        await apiFetch(`/api/jobs/${jobId}/steps/${stepName}/regenerate`, {
          method: "POST",
          body: JSON.stringify({ feedback, edited_content: editedContent }),
        });
        return await fetchJob(jobId);
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : "Failed to regenerate step");
        return null;
      }
    },
    [fetchJob]
  );

  return { job, loading, error, fetchJob, createJob, runStep, approveStep, regenerateStep };
}

"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

interface JobSummary {
  id: string;
  topic: string;
  status: string;
  current_step?: string;
  created_at: string;
  updated_at: string;
}

const statusColors: Record<string, string> = {
  pending: "bg-muted text-muted-foreground",
  running: "bg-blue-500/20 text-blue-700",
  paused: "bg-yellow-500/20 text-yellow-700",
  completed: "bg-green-500/20 text-green-700",
  failed: "bg-red-500/20 text-red-700",
};

export default function DashboardPage() {
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [fetching, setFetching] = useState(true);

  const fetchJobs = useCallback(async () => {
    try {
      const data = await apiFetch<JobSummary[]>("/api/jobs");
      setJobs(data);
    } catch {
      // ignore
    } finally {
      setFetching(false);
    }
  }, []);

  useEffect(() => {
    fetchJobs();
  }, [fetchJobs]);

  return (
    <div className="mx-auto max-w-5xl px-4 py-10">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold">Current Session Workflows</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Jobs live in memory only for now, so this list resets when the backend restarts.
          </p>
        </div>
        <Link href="/generate">
          <Button>New Workflow</Button>
        </Link>
      </div>

      {fetching ? (
        <p className="text-muted-foreground">Loading...</p>
      ) : jobs.length === 0 ? (
        <Card>
          <CardContent className="py-10 text-center">
            <p className="text-muted-foreground mb-4">No workflows yet</p>
            <Link href="/generate">
              <Button>Create your first workflow</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {jobs.map((job) => (
            <Link key={job.id} href={`/generate/${job.id}`}>
              <Card className="hover:border-primary/50 transition cursor-pointer">
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-lg">{job.topic}</CardTitle>
                    <Badge className={statusColors[job.status] || ""} variant="secondary">
                      {job.status}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="flex gap-4 text-sm text-muted-foreground">
                    {job.current_step && <span>Current step: {job.current_step}</span>}
                    <span>Created: {new Date(job.created_at).toLocaleDateString()}</span>
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

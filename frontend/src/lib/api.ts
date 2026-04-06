const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function setTokens(...args: [string, string]) {
  void args;
}

export function clearTokens() {}

export async function apiFetch<T = unknown>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${path}`;

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  const res = await fetch(url, { ...options, headers });

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `API error ${res.status}`);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export function getWsUrl(jobId: string): string {
  const wsBase = API_BASE.replace("http", "ws");
  return `${wsBase}/ws/jobs/${jobId}`;
}

export function getFileUrl(jobId: string, filename: string): string {
  return `${API_BASE}/api/jobs/${jobId}/files/${filename}`;
}

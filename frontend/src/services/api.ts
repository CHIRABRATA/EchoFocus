import type { HealthResponse } from "../types/health";
import type { MediaListResponse, MediaRecord } from "../types/media";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ??
  "http://127.0.0.1:8000/api/v1";

const API_ORIGIN = API_BASE_URL.replace(/\/api\/v1$/, "");

export function resolveMediaUrl(relativePath: string): string {
  if (relativePath.startsWith("http")) return relativePath;
  return `${API_ORIGIN}${relativePath}`;
}

async function parseError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string };
    if (body.detail) return body.detail;
  } catch {
    // Fall back to HTTP status message
  }
  return `Backend responded with HTTP ${response.status}`;
}

export async function fetchSystemHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE_URL}/health`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(await parseError(response));
  }
  return (await response.json()) as HealthResponse;
}

export async function uploadVideoFile(file: File): Promise<MediaRecord> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/media/upload`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await parseError(response));
  }
  return (await response.json()) as MediaRecord;
}

export async function fetchMediaList(): Promise<MediaListResponse> {
  const response = await fetch(`${API_BASE_URL}/media`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(await parseError(response));
  }
  return (await response.json()) as MediaListResponse;
}

export async function fetchMediaById(mediaId: string): Promise<MediaRecord> {
  const response = await fetch(`${API_BASE_URL}/media/${mediaId}`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(await parseError(response));
  }
  return (await response.json()) as MediaRecord;
}

export async function deleteMediaById(mediaId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/media/${mediaId}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error(await parseError(response));
  }
}

/**
 * API base URL.
 * - In the browser: NEXT_PUBLIC_API_URL (inlined at build time, must be reachable by the user).
 * - On the server (SSR inside Docker): API_URL, e.g. http://backend:3000/api.
 */
export function getApiUrl(): string {
  if (typeof window === 'undefined') {
    return process.env.API_URL || process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3000/api';
  }
  return process.env.NEXT_PUBLIC_API_URL || 'http://localhost:3000/api';
}

export async function apiGet<T>(path: string): Promise<T | null> {
  const res = await fetch(`${getApiUrl()}${path}`);
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`API ${path} failed with ${res.status}`);
  return (await res.json()) as T;
}

export async function fetchArticles<T = unknown>(): Promise<T[]> {
  return (await apiGet<T[]>('/articles')) ?? [];
}

import type { SuiteRun, SuiteSummary } from './types';
const BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';
async function get<T>(path: string): Promise<T> {
  const r = await fetch(BASE + path);
  if (!r.ok) throw new Error(`API ${r.status}: ${await r.text()}`);
  return r.json() as Promise<T>;
}
export const fetchSuites = (env: string) => get<SuiteSummary[]>(`/api/suites${env === 'ALL' ? '' : `?environment=${encodeURIComponent(env)}`}`);
export const fetchRuns = (suite: string, env: string) =>
  get<Omit<SuiteRun, 'results'>[]>(`/api/suites/${encodeURIComponent(suite)}/runs?environment=${encodeURIComponent(env)}&limit=30`);
export const fetchRun = (id: number) => get<SuiteRun>(`/api/runs/${id}`);

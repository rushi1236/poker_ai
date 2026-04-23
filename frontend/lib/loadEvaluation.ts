import type { EvaluationReport, RepresentativeHandsBundle } from "./evaluationTypes";

async function loadJson<T>(path: string): Promise<T> {
  const response = await fetch(path, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Unable to load ${path}: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export function loadEvaluationReport(): Promise<EvaluationReport> {
  return loadJson<EvaluationReport>("/data/eval/evaluation_report.json");
}

export function loadRepresentativeHands(): Promise<RepresentativeHandsBundle> {
  return loadJson<RepresentativeHandsBundle>("/data/eval/representative_hands.json");
}

export function pct(value?: number, digits = 1): string {
  return `${((value ?? 0) * 100).toFixed(digits)}%`;
}

export function signed(value?: number, digits = 1): string {
  const numeric = value ?? 0;
  return `${numeric >= 0 ? "+" : ""}${numeric.toFixed(digits)}`;
}

export function compactPath(path?: string): string {
  if (!path) return "not available";
  const parts = path.split("/");
  return parts.slice(Math.max(0, parts.length - 4)).join("/");
}

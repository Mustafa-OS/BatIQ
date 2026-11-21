import type {
  ActionType,
  AnalysisOut,
  AnalyzeRequest,
  ConsentRequest,
  DataDeletionResult,
  DrillOut,
  ErrorBody,
  EventCorrection,
  HealthOut,
  LandmarksPayload,
  MetricDefinitionOut,
  PreferencesPatch,
  SessionList,
  SessionOut,
  TrendOut,
  UploadLimits,
  UserOut,
} from "@batiq/contracts";

export const API_BASE = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8100").replace(/\/+$/, "");

/** Error carrying the API's stable error envelope `{error: {code, message, fix, detail}}`. */
export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly fix: string | null;
  readonly detail: Record<string, unknown>;

  constructor(status: number, body: Partial<ErrorBody> & { code: string; message: string }) {
    super(body.message);
    this.name = "ApiError";
    this.status = status;
    this.code = body.code;
    this.fix = body.fix ?? null;
    this.detail = (body.detail as Record<string, unknown>) ?? {};
  }
}

export function networkError(): ApiError {
  return new ApiError(0, {
    code: "API_UNREACHABLE",
    message: `Can't reach the BatIQ analysis service at ${API_BASE}.`,
    fix: "Start it with `make api` (or `make dev`) and reload this page.",
  });
}

export async function parseError(res: Response): Promise<ApiError> {
  try {
    const data = await res.json();
    if (data && typeof data === "object" && data.error?.code) return new ApiError(res.status, data.error);
  } catch {
    /* fall through */
  }
  return new ApiError(res.status, { code: `HTTP_${res.status}`, message: res.statusText || "Request failed." });
}

type Body = Record<string, unknown> | unknown[];

async function request<T>(path: string, init: Omit<RequestInit, "body"> & { body?: Body } = {}): Promise<T> {
  const { body, headers, ...rest } = init;
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...rest,
      headers: { Accept: "application/json", ...(body ? { "Content-Type": "application/json" } : {}), ...headers },
      body: body ? JSON.stringify(body) : undefined,
      cache: "no-store",
    });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw networkError();
  }
  if (!res.ok) throw await parseError(res);
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

const q = (params: Record<string, string | number | undefined | null>) => {
  const s = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null && v !== "") s.set(k, String(v));
  const str = s.toString();
  return str ? `?${str}` : "";
};

export const api = {
  health: () => request<HealthOut>("/api/v1/health"),
  limits: () => request<UploadLimits>("/api/v1/limits"),
  definitions: (action?: ActionType) => request<MetricDefinitionOut[]>(`/api/v1/metrics/definitions${q({ action })}`),
  drills: (action?: ActionType) => request<DrillOut[]>(`/api/v1/drills${q({ action })}`),

  me: () => request<UserOut>("/api/v1/users/me"),
  consent: (body: ConsentRequest) => request<UserOut>("/api/v1/users/me/consent", { method: "POST", body }),
  updatePreferences: (patch: PreferencesPatch) => request<UserOut>("/api/v1/users/me/preferences", { method: "PATCH", body: patch }),
  deleteAllData: () => request<DataDeletionResult>("/api/v1/users/me/data", { method: "DELETE" }),

  sessions: (type?: ActionType | null, limit = 50, offset = 0) => request<SessionList>(`/api/v1/sessions${q({ type, limit, offset })}`),
  session: (id: string, signal?: AbortSignal) => request<SessionOut>(`/api/v1/sessions/${id}`, { signal }),
  analysis: (id: string, signal?: AbortSignal) => request<AnalysisOut>(`/api/v1/sessions/${id}/analysis`, { signal }),
  landmarks: (id: string, signal?: AbortSignal) => request<LandmarksPayload>(`/api/v1/sessions/${id}/landmarks`, { signal }),
  analyze: (id: string, body: AnalyzeRequest = {}) => request<SessionOut>(`/api/v1/sessions/${id}/analyze`, { method: "POST", body: body as Body }),
  cancel: (id: string) => request<SessionOut>(`/api/v1/sessions/${id}/cancel`, { method: "POST" }),
  patchEvents: (id: string, corrections: EventCorrection[]) =>
    request<AnalysisOut>(`/api/v1/sessions/${id}/events`, { method: "PATCH", body: { corrections } }),
  regenerateFeedback: (id: string) => request<SessionOut>(`/api/v1/sessions/${id}/feedback`, { method: "POST" }),
  deleteSession: (id: string) => request<void>(`/api/v1/sessions/${id}`, { method: "DELETE" }),
  trends: (type: ActionType, metric: string) => request<TrendOut>(`/api/v1/trends${q({ type, metric })}`),
};

export interface UploadParams {
  file: File;
  actionType: ActionType;
  trimStartMs?: number | null;
  trimEndMs?: number | null;
  cameraPosition?: string | null;
  idempotencyKey: string;
  onProgress?: (loaded: number, total: number) => void;
}

export interface UploadHandle {
  promise: Promise<SessionOut>;
  abort: () => void;
}

/** Multipart upload via XHR (fetch has no upload progress). Retries with the same key are idempotent. */
export function uploadClip(p: UploadParams): UploadHandle {
  const xhr = new XMLHttpRequest();
  const promise = new Promise<SessionOut>((resolve, reject) => {
    const form = new FormData();
    form.set("file", p.file, p.file.name);
    form.set("action_type", p.actionType);
    form.set("auto_analyze", "true");
    if (p.trimStartMs != null) form.set("trim_start_ms", String(Math.round(p.trimStartMs)));
    if (p.trimEndMs != null) form.set("trim_end_ms", String(Math.round(p.trimEndMs)));
    if (p.cameraPosition) form.set("camera_position", p.cameraPosition);

    xhr.open("POST", `${API_BASE}/api/v1/sessions`);
    xhr.setRequestHeader("Accept", "application/json");
    xhr.setRequestHeader("Idempotency-Key", p.idempotencyKey);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) p.onProgress?.(e.loaded, e.total);
    };
    xhr.onload = async () => {
      const res = new Response(xhr.responseText, { status: xhr.status, statusText: xhr.statusText });
      if (xhr.status >= 200 && xhr.status < 300) resolve(JSON.parse(xhr.responseText) as SessionOut);
      else reject(await parseError(res));
    };
    xhr.onerror = () => reject(networkError());
    xhr.onabort = () => reject(new DOMException("Upload cancelled", "AbortError"));
    xhr.send(form);
  });
  return { promise, abort: () => xhr.abort() };
}

export function isAbort(e: unknown): boolean {
  return e instanceof DOMException && e.name === "AbortError";
}

export function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) return crypto.randomUUID();
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;
}

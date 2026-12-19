// Browser calls go through the Next rewrite (/api -> API_URL), so one origin works over the SSH tunnel.
export type Invite = {
  role_title: string;
  duration_s: number;
  candidate_name: string;
  status: string;
  consented: boolean;
  rules: string;
};
export type Join = { livekit_url: string; token: string; room: string };

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, init);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, body.detail ?? "Something went wrong.");
  return body as T;
}

export const getInvite = (t: string) => call<Invite>(`/i/${t}`);

export function consent(t: string, resume: File | null) {
  const form = new FormData();
  form.set("agreed", "true");
  if (resume) form.set("resume", resume);
  return call<{ consented: boolean }>(`/i/${t}/consent`, { method: "POST", body: form });
}

export const join = (t: string) => call<Join>(`/i/${t}/join`, { method: "POST" });

export const minutes = (s: number) => `${Math.round(s / 60)} min`;

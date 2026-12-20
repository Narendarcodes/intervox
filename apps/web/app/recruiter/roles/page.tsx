"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ApiError, call } from "@/lib/api";
import { Icon } from "@/lib/icons";
import { InvitePanel } from "./invite-panel";

type Role = {
  id: string;
  title: string;
  duration_s: number;
  criteria: { id: string; name: string }[];
  questions: unknown[];
  created_at: string;
};

const fmt = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });

export default function Roles() {
  const router = useRouter();
  const [roles, setRoles] = useState<Role[] | null>(null);
  const [error, setError] = useState("");
  const [open, setOpen] = useState<Role | null>(null);

  useEffect(() => {
    call<{ roles: Role[] }>("/roles")
      .then((r) => setRoles(r.roles))
      .catch((e) => (e instanceof ApiError && e.status === 401 ? router.replace("/recruiter/sign-in") : setError(e.message)));
  }, [router]);

  return (
    <>
      <div className="head">
        <div style={{ minWidth: 0 }}>
          <h1>Roles</h1>
          <p className="sub">Each role carries its own questions and criteria. Invite candidates from here.</p>
        </div>
        <Link className="btn" href="/recruiter/roles/new" style={{ flex: "none" }}>
          <Icon name="plus" />
          New role
        </Link>
      </div>
      {error && <div className="note alert">{error}</div>}
      {roles?.length === 0 && (
        <div className="panel">
          <h3>No roles yet</h3>
          <p className="sub">Create a role first, then invite candidates to it.</p>
        </div>
      )}
      {roles?.map((r) => (
        <div key={r.id} className="card" style={{ padding: 20, marginBottom: 14 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 20 }}>
            <div style={{ minWidth: 0 }}>
              <h3>{r.title}</h3>
              <p className="meta" style={{ marginTop: 4 }}>
                {Math.round(r.duration_s / 60)} min · {r.criteria.length} criteria · {r.questions.length} questions ·
                created {fmt.format(new Date(r.created_at))}
              </p>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 10 }}>
                {r.criteria
                  .filter((c) => c.name?.trim())
                  .map((c) => (
                    <span key={c.id} className="chip line">
                      {c.name}
                    </span>
                  ))}
              </div>
            </div>
            <button className="btn sm ghost" style={{ flex: "none" }} onClick={() => setOpen(open?.id === r.id ? null : r)}>
              <Icon name="users" size={16} />
              Invite
            </button>
          </div>
          {open?.id === r.id && (
            <div style={{ marginTop: 18, paddingTop: 18, borderTop: "1px solid var(--line)" }}>
              <InvitePanel roleId={r.id} onClose={() => setOpen(null)} />
            </div>
          )}
        </div>
      ))}
    </>
  );
}

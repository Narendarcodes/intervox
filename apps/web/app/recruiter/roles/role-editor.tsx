"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ApiError } from "@/lib/api";
import { Icon } from "@/lib/icons";
import {
  createInvite,
  createRole,
  getRole,
  suggestRole,
  updateRole,
  type Criterion,
  type Question,
  type RoleIn,
} from "@/lib/recruiter";

const LENGTHS = [600, 900, 1200, 1800];
const crit = (i: number): Criterion => ({ id: `c${i}`, name: "", description: "", weight: 1, anchors: ["", "", "", ""] });
const ques = (i: number): Question => ({ id: `q${i}`, text: "", criteria: [], weight: 1 });
/** First free `${prefix}${n}` id; existing ids may have any shape (API-created roles). */
const nextId = (items: { id: string }[], prefix: string) => {
  let n = items.length + 1;
  while (items.some((x) => x.id === `${prefix}${n}`)) n += 1;
  return `${prefix}${n}`;
};
const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });

/** New role (no roleId) or edit an existing one (roleId). ADR-6: roles are editable anytime. */
export function RoleEditor({ roleId }: { roleId?: string }) {
  const router = useRouter();
  const editing = !!roleId;
  const [title, setTitle] = useState("");
  const [jd, setJd] = useState("");
  const [duration, setDuration] = useState(900);
  const [criteria, setCriteria] = useState([crit(1), crit(2), crit(3)]);
  const [questions, setQuestions] = useState([ques(1)]);
  const [createdId, setCreatedId] = useState("");
  const [loading, setLoading] = useState(editing);
  const [error, setError] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [link, setLink] = useState("");
  const [expires, setExpires] = useState("");
  const [copied, setCopied] = useState(false);
  const [drafting, setDrafting] = useState(false);
  const locked = !editing && !!createdId;

  const fail = (e: unknown) =>
    e instanceof ApiError && e.status === 401 ? router.replace("/recruiter/sign-in") : setError((e as Error).message);

  useEffect(() => {
    if (!roleId) return;
    getRole(roleId)
      .then((r) => {
        setTitle(r.title);
        setJd(r.jd);
        setDuration(r.duration_s);
        setCriteria(r.criteria);
        setQuestions(r.questions);
        setLoading(false);
      })
      .catch((e) => {
        setLoading(false);
        fail(e);
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [roleId]);

  const setC = (i: number, p: Partial<Criterion>) => setCriteria((cs) => cs.map((c, j) => (j === i ? { ...c, ...p } : c)));
  const setQ = (i: number, p: Partial<Question>) => setQuestions((qs) => qs.map((q, j) => (j === i ? { ...q, ...p } : q)));
  const total = criteria.reduce((s, c) => s + c.weight, 0);
  const ready = title.trim() && jd.trim() && criteria.every((c) => c.name.trim()) && questions.every((q) => q.text.trim());

  async function save() {
    setError("");
    const named = criteria.map((c) => ({ ...c, anchors: c.anchors.map((a) => a.trim()).filter(Boolean) }));
    const body: RoleIn = { title, jd, criteria: named, questions, duration_s: duration };
    if (editing) {
      await updateRole(roleId, body).then(() => router.push("/recruiter/roles"), fail);
    } else {
      await createRole(body).then((r) => setCreatedId(r.id), fail);
    }
  }

  async function draft() {
    setError("");
    setDrafting(true);
    try {
      const s = await suggestRole(title, jd);
      setCriteria(s.criteria);
      setQuestions(s.questions);
    } catch {
      setError("We couldn't draft this one. Write the criteria and questions yourself, or try again.");
    } finally {
      setDrafting(false);
    }
  }

  async function invite() {
    setError("");
    setCopied(false);
    await createInvite(createdId, name, email).then((r) => (setLink(r.url), setExpires(r.expires_at)), fail);
  }

  if (loading) {
    return (
      <div className="panel">
        <h3>Loading role…</h3>
      </div>
    );
  }

  return (
    <>
      <div className="head">
        <div>
          <h1>{editing ? "Edit role" : locked ? title : "New role"}</h1>
          <p className="sub">
            {editing
              ? "Changes apply to interviews that haven't started yet. Anyone mid-interview keeps the questions they began with."
              : locked
                ? "Created. Every candidate gets the same questions and is scored on the same criteria. You can edit the role anytime from the roles list."
                : "Write the questions and the criteria they're scored on. You can edit the role later from the roles list."}
          </p>
        </div>
        {locked ? (
          <span className="chip"><Icon name="check" size={16} />Created</span>
        ) : (
          <div style={{ display: "flex", gap: 10 }}>
            <button className="btn ghost" disabled={!jd.trim() || drafting} onClick={draft}>
              <Icon name="plus" />{drafting ? "Drafting…" : "Draft with AI"}
            </button>
            <button className="btn" disabled={!ready} onClick={save}>
              <Icon name={editing ? "check" : "plus"} />{editing ? "Save changes" : "Create role"}
            </button>
          </div>
        )}
      </div>
      {error && <div className="note alert" style={{ marginBottom: 18 }}>{error}</div>}
      <fieldset disabled={locked} style={{ border: 0, display: "grid", gridTemplateColumns: "380px 1fr", gap: 28, alignItems: "start" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div className="field">
            <label htmlFor="title">Role title</label>
            <input id="title" className="input" value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="jd">Job description</label>
            <textarea id="jd" className="input" rows={11} value={jd} onChange={(e) => setJd(e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="len">Interview length</label>
            <select id="len" className="input mono" value={duration} onChange={(e) => setDuration(+e.target.value)}>
              {LENGTHS.map((s) => <option key={s} value={s}>{s / 60} min</option>)}
            </select>
          </div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 28 }}>
          <section style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <h2>Questions</h2>
            {questions.map((q, i) => (
              <div key={q.id} className="card" style={{ padding: "14px 16px", display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "flex", gap: 10 }}>
                  <span className="meta mono" style={{ paddingTop: 12 }}>{i + 1}</span>
                  <input aria-label={`Question ${i + 1}`} className="input" value={q.text} onChange={(e) => setQ(i, { text: e.target.value })} />
                  {questions.length > 1 && (
                    <button type="button" className="btn ghost sm" aria-label={`Remove question ${i + 1}`}
                      onClick={() => setQuestions((qs) => qs.filter((_, j) => j !== i))}><Icon name="trash" size={16} /></button>
                  )}
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", paddingLeft: 22 }}>
                  {criteria.filter((c) => c.name.trim()).map((c) => {
                    const on = q.criteria.includes(c.id);
                    return (
                      <button key={c.id} type="button" className={`chip ${on ? "cur" : "line"}`} aria-pressed={on}
                        onClick={() => setQ(i, { criteria: on ? q.criteria.filter((x) => x !== c.id) : [...q.criteria, c.id] })}>
                        {c.name}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
            {!locked && (
              <button type="button" className="btn ghost" style={{ alignSelf: "flex-start" }}
                onClick={() => setQuestions((qs) => [...qs, { ...ques(0), id: nextId(qs, "q") }])}>
                <Icon name="plus" />Add question
              </button>
            )}
          </section>
          <section style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
              <h2>Criteria</h2>
              <span className="meta mono">3 to 5, scored 1 to 4</span>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              {criteria.map((c, i) => (
                <div key={c.id} className="card" style={{ padding: 16, display: "flex", flexDirection: "column", gap: 8 }}>
                  <input aria-label={`Criterion ${i + 1} name`} className="input" placeholder="Name" value={c.name} onChange={(e) => setC(i, { name: e.target.value })} />
                  <input aria-label={`Criterion ${i + 1} description`} className="input" placeholder="What good looks like" value={c.description} onChange={(e) => setC(i, { description: e.target.value })} />
                  <label className="meta" style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    Weight
                    <input type="range" min={1} max={5} value={c.weight} onChange={(e) => setC(i, { weight: +e.target.value })} style={{ flex: 1, accentColor: "var(--forest)" }} />
                    <span className="mono">{Math.round((100 * c.weight) / total)}%</span>
                  </label>
                  {c.anchors.map((a, k) => (
                    <input key={k} aria-label={`Criterion ${i + 1} score ${k + 1}`} className="input" placeholder={`${k + 1}: what this score sounds like`}
                      value={a} onChange={(e) => setC(i, { anchors: c.anchors.map((x, m) => (m === k ? e.target.value : x)) })} />
                  ))}
                  {criteria.length > 3 && (
                    <button type="button" className="btn ghost sm" onClick={() => setCriteria((cs) => cs.filter((_, j) => j !== i))}>Remove</button>
                  )}
                </div>
              ))}
            </div>
            {!locked && criteria.length < 5 && (
              <button type="button" className="btn ghost" style={{ alignSelf: "flex-start" }}
                onClick={() => setCriteria((cs) => [...cs, { ...crit(0), id: nextId(cs, "c") }])}>
                <Icon name="plus" />Add criterion
              </button>
            )}
          </section>
        </div>
      </fieldset>
      {locked && (
        <div className="panel" style={{ marginTop: 28, maxWidth: 380, display: "flex", flexDirection: "column", gap: 12, background: "var(--mint-2)" }}>
          <h3 style={{ color: "var(--forest)" }}>Invite a candidate</h3>
          <div className="field">
            <label htmlFor="cn">Name</label>
            <input id="cn" className="input" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label htmlFor="ce">Email <span className="meta">(optional)</span></label>
            <input id="ce" className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <button className="btn" disabled={!name.trim()} onClick={invite}>Create link</button>
          {link && (
            <>
              <div style={{ background: "#fff", borderRadius: 12, padding: "10px 12px", display: "flex", alignItems: "center", gap: 10 }}>
                <input readOnly aria-label="Invite link" className="mono" value={link} onFocus={(e) => e.target.select()}
                  style={{ fontSize: 12.5, flex: 1, minWidth: 0, border: 0, outline: 0, background: "transparent", color: "var(--ink)" }} />
                <button className="btn sm ghost" onClick={() => navigator.clipboard.writeText(link).then(() => setCopied(true))}>
                  <Icon name="copy" size={16} />{copied ? "Copied" : "Copy"}
                </button>
              </div>
              <div className="meta" style={{ fontSize: 13 }}>
                Works once. Expires on {day.format(new Date(expires))}.
              </div>
            </>
          )}
        </div>
      )}
    </>
  );
}

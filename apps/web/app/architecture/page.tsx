import type { Metadata } from "next";
import Link from "next/link";

import "./architecture.css";

export const metadata: Metadata = {
  title: "Architecture · Intervox",
  description:
    "Intervox system architecture: system diagram, interview engine state machine, data model, latency budget, strike rules and the 10k-concurrent scale design.",
};

/** AC-9.5 number tags. `Dt` = design target (DESIGN.md, not measured), `InCode` = implemented constant. */
function Dt() {
  return <span className="tag dt">design target</span>;
}
function InCode() {
  return <span className="tag code">in code</span>;
}

/** docs/architecture.svg, inlined so the page needs no external file. Labels only; no metrics live here. */
function SystemDiagram() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 1600 1080"
      fontSize={18}
      className="diagram"
      role="img"
      aria-label="Intervox system architecture: browser clients, the Next.js app on Vercel, FastAPI plus agent and eval workers on Render, and managed services (LiveKit Cloud, Gnani, LLM, Postgres)"
    >
      <rect width="1600" height="1080" fill="#ffffff" />
      <text x="40" y="55" fontSize="32" fontWeight="bold" fill="#111">
        Intervox — System Architecture
      </text>
      <text x="40" y="88" fontSize="18" fill="#555">
        AI voice interviewer · Next.js · FastAPI · Postgres · LiveKit Agents · Gnani STT/TTS · LLM
      </text>
      {/* groups */}
      <rect x="40" y="130" width="300" height="420" rx="14" fill="#f3f6ff" stroke="#9fb3ff" />
      <text x="60" y="162" fontWeight="bold" fill="#3550c8">
        Browser
      </text>
      <rect x="400" y="130" width="300" height="420" rx="14" fill="#f2fbf4" stroke="#8fd0a0" />
      <text x="420" y="162" fontWeight="bold" fill="#2a8a45">
        Vercel
      </text>
      <rect x="760" y="130" width="420" height="600" rx="14" fill="#fff7ef" stroke="#f0b27a" />
      <text x="780" y="162" fontWeight="bold" fill="#c06a15">
        Render (Docker, $50 credit)
      </text>
      <rect x="1240" y="130" width="320" height="600" rx="14" fill="#f7f3ff" stroke="#b9a3f0" />
      <text x="1260" y="162" fontWeight="bold" fill="#6a45c8">
        Managed services
      </text>
      {/* boxes */}
      <g fill="#fff" stroke="#333" strokeWidth="2">
        <rect x="70" y="190" width="240" height="110" rx="10" />
        <rect x="70" y="380" width="240" height="130" rx="10" />
        <rect x="430" y="250" width="240" height="160" rx="10" />
        <rect x="800" y="190" width="340" height="120" rx="10" />
        <rect x="800" y="360" width="340" height="150" rx="10" />
        <rect x="800" y="570" width="340" height="120" rx="10" />
        <rect x="1270" y="190" width="260" height="110" rx="10" />
        <rect x="1270" y="330" width="260" height="100" rx="10" />
        <rect x="1270" y="460" width="260" height="100" rx="10" />
        <rect x="1270" y="590" width="260" height="110" rx="10" />
      </g>
      <g fill="#111">
        <text x="90" y="228" fontWeight="bold">
          Recruiter UI
        </text>
        <text x="90" y="256" fontSize="15">
          create role · list · scorecard
        </text>
        <text x="90" y="280" fontSize="15">
          decision · ops metrics
        </text>
        <text x="90" y="418" fontWeight="bold">
          Candidate UI
        </text>
        <text x="90" y="446" fontSize="15">
          disclosure + consent
        </text>
        <text x="90" y="470" fontSize="15">
          mic check · live voice
        </text>
        <text x="90" y="494" fontSize="15">
          LiveKit client SDK
        </text>
        <text x="450" y="290" fontWeight="bold">
          Next.js 15 app
        </text>
        <text x="450" y="320" fontSize="15">
          / · /roles/new · /i/:token
        </text>
        <text x="450" y="344" fontSize="15">
          /interviews/:id · /ops/:id
        </text>
        <text x="450" y="368" fontSize="15">
          /architecture
        </text>
        <text x="450" y="392" fontSize="15">
          Astryx + LiveKit React
        </text>
        <text x="820" y="228" fontWeight="bold">
          FastAPI
        </text>
        <text x="820" y="256" fontSize="15">
          REST · passcode · consent gate (409)
        </text>
        <text x="820" y="280" fontSize="15">
          LiveKit token issuer + agent dispatch
        </text>
        <text x="820" y="398" fontWeight="bold">
          Agent worker (LiveKit Agents)
        </text>
        <text x="820" y="426" fontSize="15">
          VAD + turn detector · barge-in
        </text>
        <text x="820" y="450" fontSize="15">
          own interview state machine
        </text>
        <text x="820" y="474" fontSize="15">
          checkpoint every turn · metrics
        </text>
        <text x="820" y="498" fontSize="15">
          stateless → resume on any worker
        </text>
        <text x="820" y="608" fontWeight="bold">
          Eval worker
        </text>
        <text x="820" y="636" fontSize="15">
          polls eval_jobs · strong LLM (JSON)
        </text>
        <text x="820" y="660" fontSize="15">
          verify_quotes · not-assessed = null
        </text>
        <text x="1290" y="228" fontWeight="bold">
          LiveKit Cloud SFU
        </text>
        <text x="1290" y="256" fontSize="15">
          WebRTC audio · AEC
        </text>
        <text x="1290" y="280" fontSize="15">
          reconnects · rooms iv_&lt;id&gt;
        </text>
        <text x="1290" y="368" fontWeight="bold">
          Gnani.ai
        </text>
        <text x="1290" y="396" fontSize="15">
          Prisma STT · TTS (en-IN)
        </text>
        <text x="1290" y="418" fontSize="15">
          livekit-plugins-gnani
        </text>
        <text x="1290" y="498" fontWeight="bold">
          LLM API
        </text>
        <text x="1290" y="526" fontSize="15">
          fast: live turns
        </text>
        <text x="1290" y="548" fontSize="15">
          strong: evaluation
        </text>
        <text x="1290" y="628" fontWeight="bold">
          Postgres (Neon)
        </text>
        <text x="1290" y="656" fontSize="15">
          roles · interviews · turns
        </text>
        <text x="1290" y="680" fontSize="15">
          turn_metrics · eval_jobs · evals
        </text>
      </g>
      <defs>
        <marker id="a" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto">
          <path d="M0,0 L10,5 L0,10 z" fill="#333" />
        </marker>
        <marker id="b" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto">
          <path d="M0,0 L10,5 L0,10 z" fill="#d0342c" />
        </marker>
      </defs>
      <g stroke="#333" strokeWidth="2" fill="none" markerEnd="url(#a)">
        <path d="M310 245 L430 300" />
        <path d="M310 445 L430 370" />
        <path d="M670 300 L800 250" />
        <path d="M1140 250 L1270 245" />
        <path d="M1140 400 L1270 380" />
        <path d="M1140 470 L1270 510" />
        <path d="M1140 620 L1270 540" />
        <path d="M1140 490 L1270 630" />
        <path d="M1140 290 L1270 615" />
        <path d="M1140 670 L1270 660" />
      </g>
      <g stroke="#d0342c" strokeWidth="3" fill="none" markerEnd="url(#b)" strokeDasharray="8 5">
        <path d="M190 510 V 760 H 1580 V 245 H 1535" />
        <path d="M1270 270 L1140 380" />
      </g>
      <text x="760" y="752" fill="#d0342c" fontSize="16">
        WebRTC audio (candidate ⇄ SFU ⇄ agent)
      </text>
      {/* legend / flow */}
      <rect x="40" y="780" width="1520" height="270" rx="12" fill="#fafafa" stroke="#ddd" />
      <text x="60" y="812" fontWeight="bold">
        Flow
      </text>
      <g fontSize="15" fill="#222">
        <text x="60" y="840">1. Recruiter creates role (criteria, weights, duration) → invite link</text>
        <text x="60" y="866">2. Candidate: AI disclosure → consent stored → mic check</text>
        <text x="60" y="892">3. /join (409 without consent) → LiveKit token + agent dispatch</text>
        <text x="60" y="918">4. Agent: ask → listen → decide (probe | next) → checkpoint each turn</text>
        <text x="60" y="944">5. Drop / redeploy → any worker reloads state, resumes same question</text>
        <text x="60" y="970">6. Completed → eval_jobs → per-criterion score + verified quotes</text>
        <text x="60" y="996">7. Recruiter reviews scorecard → advance / reject / hold (human decides)</text>
        <text x="60" y="1030" fill="#666">
          Scale (design only): stateless workers, SFU, PgBouncer, queue for evals
        </text>
      </g>
    </svg>
  );
}

export default function Architecture() {
  return (
    <main className="arch">
      <header className="top">
        <Link className="brand" href="/">
          intervox
        </Link>
        <nav className="topnav">
          <Link href="/recruiter">Recruiter app</Link>
          <Link href="/">Home</Link>
        </nav>
      </header>

      <div className="wrap">
        <div className="head">
          <h1>Architecture</h1>
          <p className="sub">
            How Intervox works end to end — the system, the interview engine, the data model, the latency
            budget, strike rules, and the scale design. A five-minute read for a reviewer.
          </p>
        </div>

        <nav className="jump">
          <a href="#system">System</a>
          <a href="#engine">Engine</a>
          <a href="#data">Data model</a>
          <a href="#latency">Latency budget</a>
          <a href="#strikes">Strike rules</a>
          <a href="#scale">Scale design</a>
        </nav>

        <div className="note" style={{ marginTop: 18 }}>
          <b>How to read the numbers (AC-9.5).</b> Every quantity on this page carries a tag:{" "}
          <span className="tag dt">design target</span> — a target from DESIGN.md, not measured yet ·{" "}
          <span className="tag msr">measured · run &lt;date&gt;</span> — from a real demo run; none exists
          yet, so nothing here is measured · <InCode /> — an implemented constant, source file cited.
          Section references like §11 are citations, not quantities.
        </div>

        <section className="sec" id="system">
          <div className="sechead">
            <h2>System diagram</h2>
            <span className="chip mint">DESIGN §6</span>
          </div>
          <div className="card">
            <SystemDiagram />
          </div>
          <p className="meta" style={{ marginTop: 10 }}>
            Reproduced from <code>docs/architecture.svg</code>. Numerals inside the diagram are labels —
            version numbers, HTTP status codes, step numbers — not performance quantities; every
            performance number on this page lives in the tagged tables below.
          </p>
        </section>

        <section className="sec" id="engine">
          <div className="sechead">
            <h2>Interview engine — state machine</h2>
            <span className="chip mint">DESIGN §7 · §22 · engine.py</span>
          </div>
          <div className="card">
            <div className="flow">
              <span className="st">Waiting</span>
              <span className="farrow">
                <span>candidate joined</span>
                <b>→</b>
              </span>
              <span className="st">Greeting</span>
              <span className="farrow">
                <span>greeting spoken</span>
                <b>→</b>
              </span>
              <span className="st">Asking q_i</span>
              <span className="farrow">
                <span>question spoken · barge-in</span>
                <b>→</b>
              </span>
              <span className="st">Listening</span>
              <span className="farrow">
                <span>end of turn</span>
                <b>→</b>
              </span>
              <span className="st">Deciding</span>
              <span className="farrow">
                <span>close</span>
                <b>→</b>
              </span>
              <span className="st">Closing</span>
              <span className="farrow">
                <span>goodbye spoken</span>
                <b>→</b>
              </span>
              <span className="st end">Completed</span>
            </div>
            <p className="meta" style={{ marginTop: 12 }}>
              Deciding loops back to Asking on probe or next — the transitions below; it reaches Closing
              only on close.
            </p>
            <table className="t" style={{ marginTop: 8 }}>
              <thead>
                <tr>
                  <th>From</th>
                  <th>On</th>
                  <th>To</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td className="mono">Deciding</td>
                  <td>
                    probe — a follow-up on the same question, at most <b>2</b> per question <InCode />{" "}
                    <span className="meta">(max_probes)</span>, within the question time budget
                  </td>
                  <td className="mono">Asking — same q_i</td>
                </tr>
                <tr>
                  <td className="mono">Deciding</td>
                  <td>next</td>
                  <td className="mono">Asking — next question</td>
                </tr>
                <tr>
                  <td className="mono">Deciding</td>
                  <td>
                    close — last question, or <b>100%</b> of the planned duration reached <InCode />
                  </td>
                  <td className="mono">Closing</td>
                </tr>
                <tr>
                  <td className="mono">Asking · Listening</td>
                  <td>disconnect</td>
                  <td className="mono">Paused</td>
                </tr>
                <tr>
                  <td className="mono">Paused</td>
                  <td>
                    rejoin within <b>10 min</b> <InCode /> <span className="meta">(rejoin_window_s)</span>
                  </td>
                  <td className="mono">Asking — welcome-back line, current question repeated</td>
                </tr>
                <tr>
                  <td className="mono">Paused</td>
                  <td>
                    no rejoin within <b>10 min</b> <InCode />
                  </td>
                  <td className="mono">Abandoned</td>
                </tr>
                <tr>
                  <td className="mono">any active phase</td>
                  <td>
                    hard stop at <b>+10%</b> of duration <InCode />{" "}
                    <span className="meta">(hard_end_ratio)</span>
                  </td>
                  <td className="mono">Closing</td>
                </tr>
              </tbody>
            </table>
          </div>
          <ul className="ticks" style={{ marginTop: 14 }}>
            <li>
              <b>Pure engine.</b> <code>services/agent/agent/engine.py</code> maps input event → new state
              + actions, with no I/O and no clock, so it is unit-tested without audio, LLM or DB (DESIGN
              §18).
            </li>
            <li>
              <b>The LLM only judges.</b> Deciding is a single LLM call returning JSON — action (probe ·
              next · close), follow-up, covered criteria, answer quality. The engine owns every transition;
              the model never chooses them (docs/AGENT.md §1).
            </li>
            <li>
              <b>Checkpoint every turn.</b> After each turn the runner writes the state to{" "}
              <code>interviews.state</code> (JSONB): phase, question index, probes used, elapsed time,
              asked questions. A crashed or redeployed worker reloads the checkpoint and resumes the same
              question — no interview state lives in worker memory.
            </li>
            <li>
              <b>Barge-in.</b> LiveKit VAD + turn detector with interruptions allowed: the candidate
              talking over the agent stops TTS playback, and the partial utterance is saved as interrupted
              (DESIGN §7).
            </li>
            <li>
              <b>Beyond the §22 diagram:</b> engine.py adds one phase, <code>strike_hold</code> — see{" "}
              <a href="#strikes">Strike rules</a> below.
            </li>
          </ul>
        </section>

        <section className="sec" id="data">
          <div className="sechead">
            <h2>Data model</h2>
            <span className="chip mint">DESIGN §8 · as migrated</span>
          </div>
          <p className="body" style={{ marginBottom: 12 }}>
            Postgres (Neon) via SQLAlchemy async + Alembic. The schema starts from DESIGN §8 and has since
            gained a per-interview metrics rollup and an integrity status (see{" "}
            <code>services/api/alembic/</code>).
          </p>
          <table className="t">
            <thead>
              <tr>
                <th>Table</th>
                <th>What it holds</th>
                <th>Key columns</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="mono">roles</td>
                <td>Role definition created by the recruiter</td>
                <td className="mono">
                  id · title · jd · criteria (jsonb: key, name, weight, description, levels) · questions
                  (jsonb) · duration_s · passcode_hash · created_at
                </td>
              </tr>
              <tr>
                <td className="mono">interviews</td>
                <td>One invite and its live state</td>
                <td className="mono">
                  id · role_id → roles · candidate_name · candidate_email · invite_token (unique) ·
                  resume_text · consent_at · status · state (jsonb checkpoint) · started_at · ended_at ·
                  end_reason
                </td>
              </tr>
              <tr>
                <td className="mono">turns</td>
                <td>Transcript, one row per utterance</td>
                <td className="mono">
                  id · interview_id · seq (unique per interview) · speaker (agent | candidate) · text ·
                  started_at · ended_at · interrupted · q_index
                </td>
              </tr>
              <tr>
                <td className="mono">turn_metrics</td>
                <td>Per-turn latency and speech stats</td>
                <td className="mono">
                  turn_id (pk) · stt_ms · llm_ttft_ms · tts_ttfb_ms · e2e_ms · eou_ms · speech_ms · words ·
                  stt_confidence
                </td>
              </tr>
              <tr>
                <td className="mono">interview_metrics</td>
                <td>Per-interview rollup for the ops page</td>
                <td className="mono">
                  interview_id (pk) · e2e_p50_ms · e2e_p95_ms · talk_ratio · interruptions · reconnects ·
                  strikes · probes_total · time_used_ratio · …
                </td>
              </tr>
              <tr>
                <td className="mono">session_events</td>
                <td>Reconnects, interrupts, strikes, errors</td>
                <td className="mono">id · interview_id · kind · at · detail (jsonb)</td>
              </tr>
              <tr>
                <td className="mono">eval_jobs</td>
                <td>Eval queue, one job per interview</td>
                <td className="mono">
                  id · interview_id (unique) · status · attempts · last_error · updated_at
                </td>
              </tr>
              <tr>
                <td className="mono">evaluations</td>
                <td>The scorecard</td>
                <td className="mono">
                  interview_id (pk) · model · scores (jsonb: criterion, score or null, confidence,
                  rationale, evidence) · summary · flags (jsonb) · weighted_score · decision ·
                  decision_note · decided_at
                </td>
              </tr>
            </tbody>
          </table>
          <p className="meta" style={{ marginTop: 10 }}>
            Interview status values: invited · consented · live · paused · completed · evaluated · failed ·
            abandoned · ended_integrity. Every quote on a scorecard is verified as an exact substring of
            its transcript turn (<code>verify_quotes</code>, DESIGN §10).
          </p>
        </section>

        <section className="sec" id="latency">
          <div className="sechead">
            <h2>Latency budget — per turn</h2>
            <span className="chip mint">DESIGN §11</span>
          </div>
          <p className="body" style={{ marginBottom: 12 }}>
            End of candidate speech → first agent audio. Every value is a <b>design target</b> — no demo
            run has been recorded yet, so nothing on this page is measured (AC-9.2 stays open until one
            does).
          </p>
          <table className="t">
            <thead>
              <tr>
                <th>Stage</th>
                <th className="num">Budget</th>
                <th>Tag</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Endpointing — end of speech detected</td>
                <td className="num mono">300–500 ms</td>
                <td>
                  <Dt />
                </td>
              </tr>
              <tr>
                <td>STT — final transcript</td>
                <td className="num mono">~200 ms</td>
                <td>
                  <Dt />
                </td>
              </tr>
              <tr>
                <td>LLM — time to first token (the decide call)</td>
                <td className="num mono">~400 ms</td>
                <td>
                  <Dt />
                </td>
              </tr>
              <tr>
                <td>TTS — time to first audio byte</td>
                <td className="num mono">~250 ms</td>
                <td>
                  <Dt />
                </td>
              </tr>
              <tr>
                <td>
                  <b>Total, p50</b>
                </td>
                <td className="num mono">
                  <b>≤ 1.5 s</b>
                </td>
                <td>
                  <Dt />
                </td>
              </tr>
            </tbody>
          </table>
          <ul className="ticks" style={{ marginTop: 14 }}>
            <li>
              <b>How it will be measured:</b> LiveKit Agents metrics events, joined into one{" "}
              <code>turn_metrics</code> row per turn (<code>stt_ms</code>, <code>llm_ttft_ms</code>,{" "}
              <code>tts_ttfb_ms</code>, <code>e2e_ms</code>), rolled up to percentiles in{" "}
              <code>interview_metrics</code> and shown on the ops page (M5).
            </li>
            <li>
              <b>When a demo run exists,</b> its percentiles and the run date will be added here tagged{" "}
              <span className="tag msr">measured · run &lt;date&gt;</span> next to these targets.
            </li>
          </ul>
        </section>

        <section className="sec" id="strikes">
          <div className="sechead">
            <h2>Strike rules and integrity</h2>
            <span className="chip mint">matches engine.py</span>
          </div>
          <p className="body" style={{ marginBottom: 12 }}>
            Incidents during an active interview — tab hidden, mic lost, camera lost — are reported by the
            browser over the data channel; the agent can also raise mic or camera loss itself when a track
            ends. The browser only reports; the engine decides (docs/AGENT.md §7). The behavior below is
            the implemented logic in <code>services/agent/agent/engine.py</code>.
          </p>
          <table className="t">
            <thead>
              <tr>
                <th>When</th>
                <th>The engine does</th>
                <th>Constant</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>An incident is reported while the interview is active</td>
                <td>
                  Strike count increments; speech stops; the interview holds on a strike card showing the
                  incident, the chance used and a countdown; agent state goes to paused
                </td>
                <td className="mono">—</td>
              </tr>
              <tr>
                <td>The incident is cleared inside the window</td>
                <td>
                  Overlay hides, <code>strike_fixed</code> is logged, the current question is repeated and
                  the interview resumes
                </td>
                <td className="mono">
                  strike_window_s = <b>10 s</b> <InCode />
                </td>
              </tr>
              <tr>
                <td>The window expires with the incident still open</td>
                <td>
                  Interview ends — <code>ended_integrity</code>
                </td>
                <td className="mono">
                  strike_window_s = <b>10 s</b> <InCode />
                </td>
              </tr>
              <tr>
                <td>A third strike arrives (any incident)</td>
                <td>
                  Interview ends immediately — <code>ended_integrity</code>
                </td>
                <td className="mono">
                  max_strikes = <b>3</b> <InCode />
                </td>
              </tr>
              <tr>
                <td>The candidate disconnects (not a strike)</td>
                <td>
                  Paused; a rejoin inside the window resumes the same question with a welcome-back line; no
                  rejoin → <code>abandoned</code>
                </td>
                <td className="mono">
                  rejoin_window_s = <b>600 s</b> <InCode /> <span className="meta">(10 min)</span>
                </td>
              </tr>
              <tr>
                <td>The candidate asks to end</td>
                <td>
                  Always honored, even mid-strike or mid-pause — <code>ended_by_candidate</code>
                </td>
                <td className="mono">—</td>
              </tr>
            </tbody>
          </table>
          <ul className="ticks" style={{ marginTop: 14 }}>
            <li>
              <b>Integrity end is spoken and logged:</b> <i>We have to stop here. Your answers so far will
              be reviewed.</i> The status becomes <code>ended_integrity</code> and the event lands in{" "}
              <code>session_events</code>.
            </li>
            <li>
              <b>Integrity never changes a score.</b> Flags are listed separately on the scorecard and
              never alter the evaluation (DESIGN §10).
            </li>
          </ul>
        </section>

        <section className="sec" id="scale">
          <div className="sechead">
            <h2>Scaling to 10k concurrent interviews</h2>
            <Dt />
            <span className="tag nb">design — not built</span>
          </div>
          <p className="body" style={{ marginBottom: 12 }}>
            Everything in this section is a design for scale, not built today (DESIGN §13). The seams
            below are small interfaces built now so each piece can be swapped later without touching
            interview logic (DESIGN §13a).
          </p>
          <ul className="ticks">
            <li>
              <b>Stateless agent workers.</b> All interview state in Postgres, so any worker can resume
              any room — ~<b>25–50</b> <Dt /> sessions per <b>4</b>-vCPU <Dt /> worker → <b>200–400</b>{" "}
              <Dt /> workers, autoscaled on LiveKit dispatch queue depth.
            </li>
            <li>
              <b>LiveKit Cloud SFU</b> scales rooms horizontally — <b>1</b> <Dt /> room = <b>2</b> <Dt />{" "}
              participants, audio only, ~<b>50 kbps</b> <Dt /> each.
            </li>
            <li>
              <b>Postgres.</b> PgBouncer in front, <code>turns</code> partitioned by month, write-behind
              batching of metrics.
            </li>
            <li>
              <b>Eval.</b> <code>eval_jobs</code> moves to SQS / Redis Streams with autoscaled workers;
              per-provider token-bucket rate limits plus a fallback model.
            </li>
            <li>
              <b>Gnani.</b> Pooled streaming connections, region-local; backpressure queues candidates in
              a lobby with an honest wait time.
            </li>
            <li>
              <b>Failure isolation.</b> Per-dependency timeouts and circuit breakers; TTS degrades to a
              fallback voice rather than dropping the call.
            </li>
          </ul>
          <h3 style={{ margin: "22px 0 10px" }}>Seams — built now, swapped at scale (DESIGN §13a)</h3>
          <table className="t">
            <thead>
              <tr>
                <th>Seam (built now)</th>
                <th>Today</th>
                <th>At scale</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="mono">InterviewStore</td>
                <td>state + turns in Postgres, direct</td>
                <td>Postgres + PgBouncer, turns partitioned</td>
              </tr>
              <tr>
                <td className="mono">JobQueue</td>
                <td>eval on a Postgres table</td>
                <td>SQS / Redis Streams</td>
              </tr>
              <tr>
                <td className="mono">SpeechProvider · LLMProvider</td>
                <td>Gnani, one LLM</td>
                <td>Pooled connections, fallback providers, per-provider rate limits</td>
              </tr>
              <tr>
                <td className="mono">Agent worker</td>
                <td>a single Render instance</td>
                <td>Autoscaled pool on LiveKit dispatch depth</td>
              </tr>
              <tr>
                <td className="mono">Metrics sink</td>
                <td>
                  <code>turn_metrics</code> table
                </td>
                <td>OpenTelemetry → time-series store</td>
              </tr>
            </tbody>
          </table>
          <div className="note mint" style={{ marginTop: 14 }}>
            <b>Rule:</b> no interview state in worker memory, ever. That is what lets workers scale out
            and survive redeploys (DESIGN §13a).
          </div>
        </section>

        <footer className="src">
          <p className="meta">
            Sources: <code>DESIGN.md</code> §6 · §7 · §8 · §11 · §13 · §13a · §22 ·{" "}
            <code>docs/architecture.svg</code> · <code>docs/AGENT.md</code> ·{" "}
            <code>services/agent/agent/engine.py</code> · <code>services/api/alembic/</code>. Static page —
            server-rendered, no data fetching, no client components.
          </p>
        </footer>
      </div>
    </main>
  );
}

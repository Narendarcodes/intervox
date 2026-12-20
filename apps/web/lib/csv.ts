// Minimal CSV -> candidates parser for the recruiter's invite panel.
// Accepts a header row (name/email, candidate_name/candidate_email) or two bare
// columns in that order. Returns rows, not filtered data: the API reports bad rows.

export type Candidate = { candidate_name: string; candidate_email: string };
export type Parsed = { candidates: Candidate[]; skipped: number };

const NAME_HEADERS = ["name", "candidate", "candidate name", "candidate_name", "full name"];
const EMAIL_HEADERS = ["email", "e-mail", "candidate email", "candidate_email", "mail"];

/** Split one CSV line, honouring double quotes and doubled quotes inside them. */
function fields(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let quoted = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (quoted) {
      if (ch === '"' && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else if (ch === '"') {
        quoted = false;
      } else {
        cur += ch;
      }
    } else if (ch === '"') {
      quoted = true;
    } else if (ch === ",") {
      out.push(cur);
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur);
  return out.map((f) => f.trim());
}

export function parseCandidates(text: string): Parsed {
  const lines = text.split(/\r?\n/).filter((l) => l.trim());
  if (lines.length === 0) return { candidates: [], skipped: 0 };

  let nameAt = 0;
  let emailAt = 1;
  let start = 0;
  const head = fields(lines[0]).map((f) => f.toLowerCase());
  const n = head.findIndex((h) => NAME_HEADERS.includes(h));
  const e = head.findIndex((h) => EMAIL_HEADERS.includes(h));
  if (n !== -1 || e !== -1) {
    nameAt = n === -1 ? 0 : n;
    emailAt = e === -1 ? 1 : e;
    start = 1;
  }

  const candidates: Candidate[] = [];
  let skipped = 0;
  for (const line of lines.slice(start)) {
    const cols = fields(line);
    const candidate_name = (cols[nameAt] ?? "").trim();
    const candidate_email = (cols[emailAt] ?? "").trim();
    if (!candidate_name && !candidate_email) {
      skipped++;
      continue;
    }
    candidates.push({ candidate_name, candidate_email });
  }
  return { candidates, skipped };
}

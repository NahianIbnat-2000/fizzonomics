import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { fmt } from "../components/Charts";
import { Label, LabelKey } from "../components/Label";
import { PAPER, repoFile, useSiteJson } from "../data";

/* Research Evidence Explorer. Everything shown comes from website/public/data/results/evidence.json,
   which `python -m fizz.export_site` builds from research/claims.yaml and research/outputs/. */

export type SpecRow = {
  name: string; label: string; label_key: LabelKey; estimate: number | null; se: number | null; ci: [number, number] | null;
  p_unadjusted: number | null; p_unadjusted_method?: string; p_bootstrap?: number | null; p_adjusted: number | null;
  p_adjusted_method?: string; p_holm?: number; p_permutation?: number; p_I0?: number; n?: number; units?: number;
  sample?: string | null; measure: string; break_date?: string; min_changes?: number;
  table?: { series: string; change_pct?: number; change_pp?: number; gm_2019?: number; gm_2022_25?: number }[];
};
export type Claim = {
  id: string; hypothesis: string; question: string; claim: string; label: string; label_key: LabelKey; home: boolean;
  paper: { ref: string; dest: string }[]; code: string; caveats: string[]; specs: SpecRow[];
  verdict: { key: string; text: string }; data_note?: { share_unchanged_months: number; changes: number; sample: string };
};
export type EvidenceJson = { labels: Record<string, string>; claims: Claim[] };

const p = (x: number | null | undefined) => (x == null ? "n/a" : x < 0.001 ? "< 0.001" : x.toFixed(3));

function SpecDetail({ s }: { s: SpecRow }) {
  if (s.table) {
    return (
      <div className="table-scroll">
        <table className="data-table">
          <thead><tr><th>Series</th><th>{s.measure}</th>{s.table[0]?.gm_2019 != null && <><th>2019 (%)</th><th>2022 to 2025 (%)</th></>}</tr></thead>
          <tbody>
            {s.table.map((r) => (
              <tr key={r.series}><td>{r.series}</td><td className="mono num">{fmt(r.change_pct ?? r.change_pp ?? null, 1)}</td>
                {r.gm_2019 != null && <><td className="mono num">{r.gm_2019.toFixed(1)}</td><td className="mono num">{r.gm_2022_25?.toFixed(1)}</td></>}</tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }
  const items: [string, string][] = [
    [s.measure, s.estimate == null ? "n/a" : fmt(s.estimate, 3)],
    ["Standard error", s.se == null ? "n/a" : s.se.toFixed(3)],
    ["95% interval", s.ci ? `${fmt(s.ci[0], 3)} to ${fmt(s.ci[1], 3)}` : "n/a"],
    [`p-value${s.p_unadjusted_method ? ` (${s.p_unadjusted_method})` : " (unadjusted)"}`, p(s.p_unadjusted)],
  ];
  if (s.p_bootstrap != null) items.push(["p-value (single-test bootstrap)", p(s.p_bootstrap)]);
  items.push([`Adjusted p-value${s.p_adjusted_method ? ` (${s.p_adjusted_method})` : ""}`, s.p_adjusted == null ? "not adjusted" : p(s.p_adjusted)]);
  if (s.p_permutation != null) items.push(["p-value (permutation)", p(s.p_permutation)]);
  if (s.p_I0 != null) items.push(["p-value if all variables were stationary", p(s.p_I0)]);
  if (s.break_date) items.push(["Most likely break", s.break_date]);
  if (s.min_changes != null) items.push(["Fewest price changes on one side", String(s.min_changes)]);
  items.push(["Observations", s.n != null ? `${s.n}${s.units ? ` (${s.units} units)` : ""}` : "n/a"]);
  if (s.sample) items.push(["Sample", s.sample]);
  return (
    <dl className="evidence-grid">
      {items.map(([k, v]) => <div key={k}><dt>{k}</dt><dd className="mono">{v}</dd></div>)}
    </dl>
  );
}

export function ClaimCard({ c }: { c: Claim }) {
  const [i, setI] = useState(0);
  const s = c.specs[i];
  return (
    <article className="claim" id={`claim-${c.id}`} aria-labelledby={`q-${c.id}`}>
      <header>
        <div className="claim-tags"><span className="mono hyp-id">{c.hypothesis}</span><Label k={c.label_key} /></div>
        <h2 id={`q-${c.id}`}>{c.question}</h2>
        <p className="claim-text">{c.claim}</p>
        <p className={`verdict verdict-${c.verdict.key}`}><strong>{c.verdict.text}</strong></p>
      </header>
      {c.specs.length > 1 && (
        <div className="control">
          <label className="control-label" htmlFor={`spec-${c.id}`}>Specification</label>
          <select id={`spec-${c.id}`} value={i} onChange={(e) => setI(+e.target.value)}>
            {c.specs.map((x, j) => <option key={x.name} value={j}>{x.name}</option>)}
          </select>
        </div>
      )}
      <div className="spec-head"><strong>{s.name}</strong> <Label k={s.label_key} /></div>
      <SpecDetail s={s} />
      {c.data_note && (
        <p className="small">Data note: the corn syrup price is unchanged in {(100 * c.data_note.share_unchanged_months).toFixed(0)}% of months
          ({c.data_note.changes} changes, {c.data_note.sample}).</p>
      )}
      {c.caveats.length > 0 && <ul className="caveats">{c.caveats.map((x) => <li key={x}>{x}</li>)}</ul>}
      <p className="small">
        In the paper: {c.paper.map((r, j) => <span key={r.ref}>{j ? ", " : ""}<a href={`${PAPER}#nameddest=${r.dest}`} target="_blank" rel="noopener">{r.ref}</a></span>)}.
        {" "}Code: <a href={repoFile(c.code)}><code>{c.code}</code></a>.
      </p>
    </article>
  );
}

export default function Evidence() {
  const ev = useSiteJson<EvidenceJson>("results/evidence.json");
  const [params, setParams] = useSearchParams();
  const filter = params.get("label") ?? "all";
  const claims = useMemo(() => (ev.status === "ready" ? ev.data.claims.filter((c) => filter === "all" || c.label_key === filter) : []), [ev, filter]);
  return (
    <div className="wrap page analytical">
      <p className="eyebrow">Research Evidence Explorer</p>
      <h1>Show Me the Numbers</h1>
      <p className="lede">Each claim on this site, with the estimate behind it, its uncertainty, the tests applied, the robustness checks and the
        caveats. Switch between the main specification and the alternatives.</p>
      <p className="small">Every value is read from the research pipeline's output files. Verdicts follow fixed rules: a pre-specified
        hypothesis counts as supported only if its p-value adjusted for multiple testing is below 0.05.</p>
      {ev.status === "loading" && <p className="muted">Brewing the numbers…</p>}
      {ev.status === "missing" && <p className="empty">The evidence file appears after the pipeline exports results.</p>}
      {ev.status === "ready" && (
        <>
          <div className="control" role="group" aria-label="Filter by label">
            <span className="control-label">Show</span>
            {[["all", "All claims"], ["prespecified", "Pre-specified"], ["descriptive", "Descriptive"]].map(([k, t]) => (
              <button key={k} className={filter === k ? "chip on" : "chip"} aria-pressed={filter === k}
                      onClick={() => setParams(k === "all" ? {} : { label: k })}>{t}</button>
            ))}
          </div>
          <div className="claims">{claims.map((c) => <ClaimCard key={c.id} c={c} />)}</div>
        </>
      )}
    </div>
  );
}

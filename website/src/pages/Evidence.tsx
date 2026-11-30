import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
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
export type Classification = { role: string; question: string; model: string; estimation: string; inference: string; notes: string[] };
export type PrecisionInfo = {
  ci95_boot: [number, number]; ci90_boot: [number, number]; crit_boot_95: number; crit_romano_wolf_95: number;
  mde80_single: number; mde80_adjusted: number; equivalence_bound: number; robustness_range: [number, number] | null; robustness_n: number;
  vs_one?: { p_bootstrap: number; power_single: number };
  typical_move?: { driver_sd_pct: number; outcome_sd_pct: number; effect_estimate_pct: number; effect_upper95_pct: number; upper95_share_of_outcome_sd: number };
  driver_changes?: { share_months_changed: number; months: number };
};
export const PART: Record<string, string> = {
  prespecified: "Pre-specified", preestimation_amendment: "Amended before estimation", post_estimation: "Chosen after seeing results",
  exploratory: "Exploratory", not_applicable: "Not applicable",
};
export const ROLE: Record<string, string> = {
  confirmatory: "Confirmatory (one of the 8 corrected tests)", secondary: "Secondary cross-check", supplementary: "Supplementary (pre-registered)",
  exploratory: "Exploratory", descriptive: "Descriptive",
};
export type Claim = {
  id: string; hypothesis: string; question: string; claim: string; label: string; label_key: LabelKey; home: boolean;
  paper: { ref: string; dest: string; page: number }[]; code: string; caveats: string[]; specs: SpecRow[];
  classification: Classification; precision?: PrecisionInfo;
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
    ["95% interval (normal approximation)", s.ci ? `${fmt(s.ci[0], 3)} to ${fmt(s.ci[1], 3)}` : "n/a"],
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
      {c.precision && (
        <div className="precision-box">
          <h3>What the data can and cannot rule out <Label k="post_analysis" /></h3>
          <ul className="small">
            <li>Values outside <span className="mono">{fmt(c.precision.ci95_boot[0], 3)}</span> to <span className="mono">{fmt(c.precision.ci95_boot[1], 3)}</span> are
              ruled out (95% block-bootstrap interval{c.precision.crit_boot_95 > 2.05 ? `; critical value ${c.precision.crit_boot_95.toFixed(2)}, wider than the usual 1.96` : ""}).</li>
            <li>Smallest effect this test detects 80% of the time: <span className="mono">{fmt(c.precision.mde80_single, 3)}</span> on its own,
              {" "}<span className="mono">{fmt(c.precision.mde80_adjusted, 3)}</span> after the correction for eight tests.</li>
            <li>An equivalence test could declare the effect smaller than <span className="mono">±{fmt(c.precision.equivalence_bound, 3)}</span>, but no smaller margin.</li>
            {c.precision.vs_one && <li>Complete proportional pass-through (elasticity of one): bootstrap p = <span className="mono">{c.precision.vs_one.p_bootstrap.toFixed(3)}</span>,
              so it is {c.precision.vs_one.p_bootstrap < 0.05 ? "" : "not "}rejected at 5%.</li>}
            {c.precision.typical_move && <li>A typical {fmt(c.precision.typical_move.driver_sd_pct, 0)}% move in the driver goes with an outcome change of
              {" "}{fmt(c.precision.typical_move.effect_estimate_pct, 1)}% at the estimate and up to {fmt(c.precision.typical_move.effect_upper95_pct, 1)}% at the top of the interval
              ({fmt(c.precision.typical_move.upper95_share_of_outcome_sd, 1)} times a typical outcome change).</li>}
            {c.precision.driver_changes && c.precision.driver_changes.share_months_changed < 0.5 && <li>The driver's price changes in only
              {" "}{Math.round(100 * c.precision.driver_changes.share_months_changed)}% of months, which limits what any monthly test can learn.</li>}
            {c.precision.robustness_range && <li>Across {c.precision.robustness_n} pre-listed robustness specifications the estimate ranges from
              {" "}<span className="mono">{fmt(c.precision.robustness_range[0], 3)}</span> to <span className="mono">{fmt(c.precision.robustness_range[1], 3)}</span>.</li>}
          </ul>
          <p className="small"><Link to="/uncertainty-lab">How to read these numbers in the Uncertainty Lab</Link></p>
        </div>
      )}
      <details className="classification">
        <summary>How this claim is classified</summary>
        <dl className="class-grid">
          <div><dt>Role</dt><dd>{ROLE[c.classification.role]}</dd></div>
          <div><dt>Question</dt><dd>{PART[c.classification.question]}</dd></div>
          <div><dt>Model</dt><dd>{PART[c.classification.model]}</dd></div>
          <div><dt>Estimation</dt><dd>{PART[c.classification.estimation]}</dd></div>
          <div><dt>Inference</dt><dd>{PART[c.classification.inference]}</dd></div>
        </dl>
        {c.classification.notes.length > 0 && <ul className="small">{c.classification.notes.map((n) => <li key={n}>{n}</li>)}</ul>}
      </details>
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

import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { fmt } from "../components/Charts";
import { Label, LabelKey } from "../components/Label";
import { GITHUB, PAPER, repoFile, useSiteJson } from "../data";
import { PART, ROLE, type EvidenceJson } from "./Evidence";

type Dev = { date: string; change: string; reason: string; results_seen: string; label: string; kind: string | null; note: string | null };
type Prereg = { tag: string; commit: string; committed: string; file: string; note: string };
type Audit = {
  labels: Record<string, string>;
  coverage: { lags: number; n: number; k: number; reps: number; true_b_pos: number; coverage_hc1_b_pos: number; coverage_hc1_theta: number; coverage_nw13_b_pos: number }[];
  joint_cov: { driver: string; bandwidth: number; rank: number; dim: number; condition_number: number; positive_definite: boolean; se_ratio_joint_to_hc1_h12: number }[];
};
type Manifest = { data: { snapshot_id: string; raw_source_files: number }; paper: { version: string; pdf_sha256: string; build?: { stamped_utc: string } };
  outputs_combined_sha256: string; generated_at_commit: string | null };
type Version = { version: string; date: string; title: string; items: string[] };

const DEV_LABEL: Record<string, LabelKey | null> = { "Pre-estimation amendment": "preestimation_amendment", "Post-estimation amendment": "post_estimation", Housekeeping: null };
const DRV: Record<string, string> = { c_hfcs42: "Corn syrup", c_aluminium: "Aluminium", c_oil: "Crude oil" };

/** Renders the deviations log's light markdown (**bold** and `code`) as React nodes, without HTML injection. */
function Md({ text }: { text: unknown }) {
  const parts = String(text ?? "").split(/(\*\*[^*]+\*\*|`[^`]+`)/g).filter(Boolean);
  return <>{parts.map((t, i) => t.startsWith("**") ? <strong key={i}>{t.slice(2, -2)}</strong> : t.startsWith("`") ? <code key={i}>{t.slice(1, -1)}</code> : <span key={i}>{t}</span>)}</>;
}

export default function Transparency() {
  const ev = useSiteJson<EvidenceJson>("results/evidence.json");
  const devs = useSiteJson<Dev[]>("results/deviations.json");
  const pre = useSiteJson<Prereg>("results/preregistration.json");
  const audit = useSiteJson<Audit>("results/audit.json");
  const man = useSiteJson<Manifest>("manifest.json");
  const vers = useSiteJson<Version[]>("results/versions.json");
  const build = useSiteJson<{ commit: string; run: string }>("../build.json");
  const [kind, setKind] = useState("all");
  const rows = useMemo(() => devs.status === "ready" ? devs.data.filter((d) => kind === "all" || (kind === "bug" ? d.kind === "Bug fix" : d.label === kind)) : [], [devs, kind]);

  return (
    <div className="wrap page analytical">
      <p className="eyebrow">Research transparency</p>
      <h1>Nothing Up Our Sleeve</h1>
      <p className="lede">What was decided before the data were analysed, what changed afterwards and why, and what did not work.</p>

      <h2>Labels used on this site</h2>
      <ul className="label-legend">
        <li><Label k="prespecified" /> Fixed in the analysis plan before estimation.</li>
        <li><Label k="preestimation_amendment" /> Changed before the affected results were seen; logged with a reason.</li>
        <li><Label k="exploratory" /> Not in the plan; reported without claiming confirmation.</li>
        <li><Label k="post_estimation" /> Added after results were seen, to probe them. Never used to pick a result.</li>
        <li><Label k="post_analysis" /> Describes the precision of pre-specified estimates (intervals, power, detectable effects). Adds no new test.</li>
        <li><Label k="descriptive" /> Counts, levels and comparisons with no model.</li>
        <li><Label k="simulation" /> The Fizz Factory: assumptions chosen by the reader, not estimates.</li>
        <li><Label k="validation" /> Simulated data with known answers, used to check the methods.</li>
      </ul>

      <h2>The pre-registration</h2>
      {pre.status === "ready" && (
        <p>The analysis plan was committed as <a href={`${GITHUB}/commit/${pre.data.commit}`}><code>{pre.data.commit.slice(0, 7)}</code></a> on{" "}
          {pre.data.committed.slice(0, 10)} and tagged <a href={`${GITHUB}/blob/${pre.data.tag}/${pre.data.file}`}><code>{pre.data.tag}</code></a>. {pre.data.note}
          {" "}The original file is preserved at that tag; the current copy is <a href={repoFile(pre.data.file)}>here</a>.</p>
      )}

      <h2>Confirmatory and exploratory results</h2>
      <p>One investigation can mix planned and later choices, so each part is classified separately. "Amended before estimation" and
        "chosen after seeing results" refer to dated entries in the change log below.</p>
      {ev.status === "ready" && (
        <div className="table-scroll">
          <table className="data-table">
            <thead><tr><th>Question</th><th>Role</th><th>Model</th><th>Inference</th><th>Result</th><th>Details</th></tr></thead>
            <tbody>
              {ev.data.claims.map((c) => (
                <tr key={c.id}>
                  <td><span className="mono">{c.hypothesis}</span> {c.question}</td>
                  <td>{ROLE[c.classification.role]}</td>
                  <td>{PART[c.classification.model]}</td>
                  <td>{PART[c.classification.inference]}</td>
                  <td>{c.verdict.text}</td>
                  <td><Link to={`/evidence#claim-${c.id}`}>Evidence</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <h3>Multiple-testing procedures</h3>
      <ul className="link-list">
        <li>The eight pre-registered price-chain tests: Romano–Wolf step-down with a moving-block bootstrap (24-month blocks), Holm shown alongside.</li>
        <li>Firm layer, three commodities: wild cluster restricted bootstrap by company, Holm across the three, and a permutation test.</li>
        <li>Break tests, five links: block bootstrap p-values with Holm correction.</li>
        <li>Robustness checks and post-estimation investigations: p-values are not adjusted and are labelled as such.</li>
      </ul>

      <h2>Every change to the plan</h2>
      <div className="control" role="group" aria-label="Filter changes">
        <span className="control-label">Show</span>
        {[["all", "All"], ["Pre-estimation amendment", "Before results"], ["Post-estimation amendment", "After results"], ["bug", "Bug fixes"]].map(([k, t]) => (
          <button key={k} className={kind === k ? "chip on" : "chip"} aria-pressed={kind === k} onClick={() => setKind(k)}>{t}</button>
        ))}
      </div>
      {devs.status === "ready" && (
        <ol className="devlog">
          {rows.map((d, i) => (
            <li key={i}>
              <div className="devlog-head"><span className="mono">{d.date}</span>{DEV_LABEL[d.label] ? <Label k={DEV_LABEL[d.label]!} /> : <span className="rlabel">{d.label}</span>}
                {d.kind && <span className="rlabel rlabel-bug">{d.kind}</span>}</div>
              <p><Md text={d.change} /></p>
              <p className="small"><strong>Why:</strong> <Md text={d.reason} /> <strong>Results seen when decided:</strong> <Md text={d.results_seen} />{d.note ? ` ${d.note}` : ""}</p>
            </li>
          ))}
        </ol>
      )}

      <h2>Numerical issues and method checks</h2>
      {audit.status === "ready" && (
        <>
          <p>The joint (multi-horizon) covariance behind the simultaneous bands is full rank and positive definite but poorly conditioned, and
            the joint standard errors depend on the bandwidth. An audit in December 2026 found and fixed a missing small-sample factor (see the change log).</p>
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>Input</th><th>Bandwidth</th><th>Rank</th><th>Condition number</th><th>Positive definite</th><th>Joint / pointwise SE at 12 months</th></tr></thead>
              <tbody>{audit.data.joint_cov.map((r) => (
                <tr key={r.driver + r.bandwidth}><td>{DRV[r.driver] ?? r.driver}</td><td className="mono num">{r.bandwidth}</td><td className="mono num">{r.rank} of {r.dim}</td>
                  <td className="mono num">{r.condition_number.toFixed(0)}</td><td>{r.positive_definite ? "Yes" : "No"}</td><td className="mono num">{r.se_ratio_joint_to_hc1_h12.toFixed(2)}</td></tr>))}
              </tbody>
            </table>
          </div>
          <h3>Do the confidence intervals cover the truth? <Label k="validation" /></h3>
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>Model</th><th>Regressors</th><th>Replications</th><th>True value</th><th>Coverage of 95% interval, rises</th><th>Coverage, asymmetry</th></tr></thead>
              <tbody>{audit.data.coverage.map((r) => (
                <tr key={r.lags}><td>{r.lags} lags</td><td className="mono num">{r.k}</td><td className="mono num">{r.reps.toLocaleString()}</td><td className="mono num">{fmt(r.true_b_pos, 2)}</td>
                  <td className="mono num">{(100 * r.coverage_hc1_b_pos).toFixed(1)}%</td><td className="mono num">{(100 * r.coverage_hc1_theta).toFixed(1)}%</td></tr>))}
              </tbody>
            </table>
          </div>
          <p className="small">Simulated outcomes with the real regressors held fixed. Coverage a little below 95% means the intervals are slightly too narrow in this design,
            one reason the conclusions rest on bootstrap p-values. These are not empirical results.</p>
        </>
      )}

      <h2>Data limitations</h2>
      <ul className="link-list">
        <li>Commodity benchmarks are not the prices firms pay: firms buy under contracts, hedge and hold inventories.</li>
        <li>The corn syrup series is a contract-like list price that rarely changes, and it is not the blend most used in soft drinks.</li>
        <li>October 2025 is missing in BLS data; the most recent PPI months are preliminary.</li>
        <li>Firm margins are company-wide, and only companies listed today are included.</li>
        <li>No licensed stock price data, so shareholder returns are not studied.</li>
      </ul>

      <h2>Versions</h2>
      {vers.status === "ready" && (
        <ol className="devlog">
          {vers.data.map((v) => (
            <li key={v.version}><div className="devlog-head"><span className="mono">v{v.version}</span><span className="mono">{v.date}</span></div>
              <p><strong>{v.title}</strong></p>
              <ul className="small">{v.items.map((x) => <li key={x}><Md text={x} /></li>)}</ul></li>
          ))}
        </ol>
      )}
      <h3>This build</h3>
      {man.status === "ready" && (
        <dl className="evidence-grid">
          <div><dt>Paper version</dt><dd className="mono"><a href={PAPER} target="_blank" rel="noopener">{man.data.paper.version}</a></dd></div>
          <div><dt>Data snapshot</dt><dd className="mono">{man.data.data.snapshot_id}</dd></div>
          <div><dt>Raw source files</dt><dd className="mono">{man.data.data.raw_source_files}</dd></div>
          <div><dt>Results fingerprint</dt><dd className="mono">{man.data.outputs_combined_sha256.slice(0, 12)}</dd></div>
          <div><dt>Site built from commit</dt><dd className="mono">{build.status === "ready" ? <a href={`${GITHUB}/commit/${build.data.commit}`}>{build.data.commit.slice(0, 7)}</a> : "local build"}</dd></div>
        </dl>
      )}
      <p className="small">Full hashes: <a href={repoFile("research/manifest.json")}><code>research/manifest.json</code></a>. The deploy workflow fails if results, website data,
        paper tables, the served PDF or this manifest disagree.</p>
    </div>
  );
}

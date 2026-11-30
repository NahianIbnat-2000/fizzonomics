import { useMemo, useState } from "react";
import { BandChart, C_FALL, C_RISE, fmt } from "../components/Charts";
import { PAPER, repoFile, useSiteJson } from "../data";

/* Every number on this page is read from website/public/data/results/*.json, written by
   `python -m fizz.export_site` from the estimation outputs. Nothing is typed in. */

type Pt = { h: number; b_pos: number; se_pos: number; b_neg: number; se_neg: number; theta: number; se_theta: number };
type Irf = Record<string, { label: string; start: string; end: string; drivers: Record<string, { label: string; n_h12: number; points: Pt[] }> }>;
type Test = { id: string; label: string; estimate: number; se: number; p_raw: number; p_boot: number; p_holm: number; p_rw: number; n: number };
type Rolling = Record<string, { label: string; k: number; points: { end: string; start: string; b: number; se: number }[] }>;
type Brk = { test: string; break_date: string; p_boot: number; p_boot_holm: number; p_nw_boot: number; min_changes: number };
type Oil = { verdict: string; rows: { spec: string; test: string; estimate: number; se: number; p_boot: number; n: number }[] };
type Diag = { zero_change_share_since_1994?: Record<string, number> };

const Z = 1.96;
const S1_SPECS = ["S1_primary", "C1_S1_pre_break", "C2_S1_relative_to_food"];
const INPUTS = ["c_hfcs42", "c_aluminium", "c_oil"];
const BREAK_LABEL: Record<string, string> = {
  "S1_primary:c_hfcs42": "Corn syrup to producer prices",
  "S1_primary:c_aluminium": "Aluminium to producer prices",
  "S1_primary:c_oil": "Oil to producer prices",
  "S1_primary:c_hfcs42+c_aluminium+c_oil": "All three inputs together",
  "S2_primary:y_ppi": "Producer to shelf prices",
};
const SPEC_LABEL: Record<string, string> = {
  C1_S1_pre_break: "Before the 2020 break",
  C2_S1_relative_to_food: "Relative to grocery prices",
  C3_S1_food_lags: "Past grocery inflation as a control",
};

const pct = (v: number) => `${Math.round(v * 100)}%`;
const pfmt = (p: number | null | undefined) => (p == null ? "n/a" : p < 0.001 ? "< 0.001" : p.toFixed(3));

function Chips<T extends string>({ label, options, value, onChange }: {
  label: string; options: [T, string][]; value: T; onChange: (v: T) => void;
}) {
  return (
    <div className="control" role="group" aria-label={label}>
      <span className="control-label">{label}</span>
      {options.map(([v, t]) => (
        <button key={v} className={v === value ? "chip on" : "chip"} aria-pressed={v === value} onClick={() => onChange(v)}>{t}</button>
      ))}
    </div>
  );
}

function Findings({ irf, tests, oil, diag, breaks }: { irf?: Irf; tests?: Test[]; oil?: Oil; diag?: Diag; breaks?: Brk[] }) {
  if (!irf || !tests) return null;
  const minRw = Math.min(...tests.map((t) => t.p_rw));
  const oilFull = irf.S1_primary?.drivers.c_oil?.points.find((p) => p.h === 12);
  const oilRow = (spec: string) => oil?.rows.find((r) => r.spec === spec && r.test === "P_c_oil");
  const c1 = oilRow("C1_S1_pre_break"), c2 = oilRow("C2_S1_relative_to_food");
  const still = diag?.zero_change_share_since_1994?.c_hfcs42;
  const s2 = tests.find((t) => t.id === "S1_ppi_to_cpi");
  const s2brk = breaks?.find((b) => b.test === "S2_primary:y_ppi");
  return (
    <ul className="findings">
      <li>
        <span className="tag">Null result</span>
        <h3>No detectable pass-through from commodity prices</h3>
        <p>None of the eight pre-registered tests holds up once we correct for testing eight things at once. The
          smallest corrected p-value is <span className="mono">{minRw.toFixed(2)}</span>.</p>
      </li>
      {oilFull && (
        <li>
          <span className="tag">Reinterpreted</span>
          <h3>The oil pattern was the 2020s price surge</h3>
          <p>Over the full sample, a 1% oil rise goes with soft drink producer prices <span className="mono">{fmt(oilFull.b_pos, 2)}%</span> higher
            a year later.{c1 && <> Before the October 2020 break it is <span className="mono">{fmt(c1.estimate, 2)}%</span> (p = {pfmt(c1.p_boot)}).</>}
            {c2 && <> Measured against grocery prices it is <span className="mono">{fmt(c2.estimate, 2)}%</span>.</>}</p>
        </li>
      )}
      {still != null && (
        <li>
          <span className="tag">Data limit</span>
          <h3>Corn syrup prices barely move month to month</h3>
          <p>The USDA corn syrup price is unchanged in <span className="mono">{pct(still)}</span> of months since 1994, and
            changes often fall in January, consistent with annual contracts. Monthly data can't show pass-through that happens once a year.</p>
        </li>
      )}
      {s2 && (
        <li>
          <span className="tag">Open question</span>
          <h3>The producer-to-shelf link may have weakened</h3>
          <p>Over the full sample, a 1% producer price rise goes with shelf prices <span className="mono">{fmt(s2.estimate, 2)}%</span> higher a
            year later, an imprecise estimate. Rolling windows suggest the link was stronger before the 2000s.
            {s2brk && <> A formal break test does not confirm it (p = {pfmt(s2brk.p_boot)}).</>}</p>
        </li>
      )}
    </ul>
  );
}

function Explorer({ irf }: { irf: Irf }) {
  const [stage, setStage] = useState<"s1" | "s2">("s1");
  const [input, setInput] = useState("c_oil");
  const specOpts = S1_SPECS.filter((s) => irf[s]).map((s) => [s, s === "S1_primary" ? "Full sample (pre-registered)" : SPEC_LABEL[s]] as [string, string]);
  const [spec, setSpec] = useState("S1_primary");
  const [view, setView] = useState<"both" | "theta">("both");
  const specKey = stage === "s2" ? "S2_primary" : spec;
  const drv = stage === "s2" ? "y_ppi" : input;
  const block = irf[specKey]?.drivers[drv];
  const series = useMemo(() => {
    if (!block) return [];
    const P = block.points;
    if (view === "theta")
      return [{ key: "theta", label: "Difference: rises minus falls", short: "Difference", color: C_RISE,
        points: P.map((p) => ({ x: p.h, y: p.theta, lo: p.theta - Z * p.se_theta, hi: p.theta + Z * p.se_theta })) }];
    return [
      { key: "pos", label: "Rises: % price rise per 1% input rise", short: "Rises", color: C_RISE,
        points: P.map((p) => ({ x: p.h, y: p.b_pos, lo: p.b_pos - Z * p.se_pos, hi: p.b_pos + Z * p.se_pos })) },
      { key: "neg", label: "Falls: % price fall per 1% input fall", short: "Falls", color: C_FALL,
        points: P.map((p) => ({ x: p.h, y: p.b_neg, lo: p.b_neg - Z * p.se_neg, hi: p.b_neg + Z * p.se_neg })) },
    ];
  }, [block, view]);
  if (!block) return <p className="empty">This combination was not estimated.</p>;
  const p12 = block.points.find((p) => p.h === 12);
  const inputName = stage === "s2" ? "producer prices" : block.label.toLowerCase();
  const outName = stage === "s2" ? "shelf prices (CPI, carbonated drinks)" : "soft drink producer prices (PPI)";
  return (
    <>
      <div className="controls">
        <Chips label="Link" value={stage} onChange={setStage}
               options={[["s1", "Inputs to producer prices"], ["s2", "Producer to shelf prices"]]} />
        {stage === "s1" && (
          <>
            <Chips label="Input" value={input} onChange={setInput}
                   options={INPUTS.map((c) => [c, irf.S1_primary.drivers[c].label] as [string, string])} />
            {specOpts.length > 1 && <Chips label="Sample" value={spec} onChange={setSpec} options={specOpts} />}
          </>
        )}
        <Chips label="Show" value={view} onChange={setView}
               options={[["both", "Rises and falls"], ["theta", "Difference"]]} />
      </div>
      {p12 && (
        <p className="readout" aria-live="polite">
          After 12 months, a 1% rise in {inputName} goes with {outName} <strong className="mono">{fmt(p12.b_pos, 2)}%</strong> higher;
          a 1% fall goes with them <strong className="mono">{fmt(p12.b_neg, 2)}%</strong> lower
          {p12.b_neg < 0 && " (a negative number here means prices rose)"}.
          Equal numbers would mean rises and falls pass through alike.
        </p>
      )}
      <BandChart
        series={series}
        xTicks={[0, 3, 6, 9, 12, 15, 18, 21, 24]}
        xTickLabel={(x) => (x === 0 ? "0" : `${x}`)}
        xLabel={(x) => `Month ${x}`}
        yTitle={view === "theta" ? "Rises minus falls" : "% per 1% input change"}
        caption={`Response of ${outName} to ${inputName} over 24 months, ${irf[specKey].label}`}
        tableHeaders={["Months after the change", ...series.map((s) => s.label)] as [string, ...string[]]}
      />
      <p className="small">
        Months after the input price change on the horizontal axis. Sample: {irf[specKey].label}, regressor months {irf[specKey].start.slice(0, 7)} to {irf[specKey].end.slice(0, 7)}.
        Shaded bands are 95% intervals for each month on its own; they are not corrected for looking at 25 months or several inputs, so a band that misses zero for a few months is weak evidence.
      </p>
    </>
  );
}

function Stability({ rolling, breaks }: { rolling?: Rolling; breaks?: Brk[] }) {
  const keys = rolling ? Object.keys(rolling) : [];
  const [k, setK] = useState(keys[0] ?? "");
  const r = rolling?.[k] ?? (keys[0] ? rolling![keys[0]] : undefined);
  const series = useMemo(() => {
    if (!r) return [];
    return [{ key: "b", label: "Rises: % price rise per 1% input rise", short: "Rises", color: C_RISE,
      points: r.points.map((p, i) => ({ x: i, y: p.b, lo: p.b - Z * p.se, hi: p.b + Z * p.se })) }];
  }, [r]);
  if (!r) return null;
  const ticks = r.points.map((p, i) => [p.end, i] as const).filter(([e]) => e.endsWith("-01") && +e.slice(0, 4) % 5 === 0).map(([, i]) => i);
  return (
    <>
      <p>Each point re-estimates the 12-month response using only the 15 years ending in that month. Descriptive only: no test is run on these windows.</p>
      {keys.length > 1 && <div className="controls"><Chips label="Link" value={k || keys[0]} onChange={setK} options={keys.map((x) => [x, rolling![x].label] as [string, string])} /></div>}
      <BandChart
        series={series}
        xTicks={ticks}
        xTickLabel={(i) => r.points[i].end.slice(0, 4)}
        xLabel={(i) => `${r.points[i].start} to ${r.points[i].end}`}
        yTitle="% per 1% input rise"
        height={300}
        caption={`Rolling 15-year estimates: ${r.label}`}
        tableHeaders={["15-year window", "Rises: % price rise per 1% input rise"]}
      />
      {breaks && breaks.length > 0 && (
        <>
          <h3>Break tests</h3>
          <p className="small">Does the 12-month response shift at some date? p-values from a bootstrap, because the textbook ones are far too small here (see the deviations log).</p>
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>Link</th><th>Most likely break</th><th>p-value</th><th>Corrected for 5 tests</th><th>Reading</th></tr></thead>
              <tbody>
                {breaks.map((b) => (
                  <tr key={b.test}>
                    <td>{BREAK_LABEL[b.test] ?? b.test}</td>
                    <td className="mono">{b.break_date}</td>
                    <td className="mono num">{pfmt(b.p_boot)}</td>
                    <td className="mono num">{pfmt(b.p_boot_holm)}</td>
                    <td className="small">{b.min_changes < 10 ? "Too few price changes on one side to trust" : b.p_boot_holm < 0.05 ? "Break detected" : "No clear break"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}

export default function CommodityLab() {
  const irf = useSiteJson<Irf>("results/irf.json");
  const tests = useSiteJson<Test[]>("results/primary_tests.json");
  const rolling = useSiteJson<Rolling>("results/rolling.json");
  const breaks = useSiteJson<Brk[]>("results/breaks.json");
  const oil = useSiteJson<Oil>("results/oil_check.json");
  const diag = useSiteJson<Diag>("results/diagnostics.json");
  const v = <T,>(s: { status: string; data?: T }) => (s.status === "ready" ? (s as { data: T }).data : undefined);
  const oilRows = v(oil)?.rows.filter((r) => r.test === "P_c_oil") ?? [];

  return (
    <div className="wrap page analytical">
      <p className="eyebrow">Flagship study</p>
      <h1>The Price of a Bubble</h1>
      <p className="lede">
        Do corn syrup, aluminium and energy prices move through to the prices US soft drink makers charge, and then to
        what shoppers pay? And do prices rise faster than they fall?
      </p>
      <aside className="status-note" role="note">
        <span className="tag progress">Results in</span>
        <div>
          First estimates from the pre-registered plan, plus the checks that followed. Working paper, not peer-reviewed.
          Every result is an association with observed price changes, not the effect of a controlled experiment.
          {" "}<a href={PAPER} target="_blank" rel="noopener">Read the full report (PDF)</a>.
        </div>
      </aside>

      {irf.status === "loading" && <p className="muted">Brewing the numbers…</p>}
      {irf.status === "missing" && <p className="empty">Results appear here after the estimation pipeline runs.</p>}

      <h2>What we found</h2>
      <Findings irf={v(irf)} tests={v(tests)} oil={v(oil)} diag={v(diag)} breaks={v(breaks)} />

      {irf.status === "ready" && (
        <>
          <h2>Explore the estimates</h2>
          <Explorer irf={irf.data} />
        </>
      )}

      {tests.status === "ready" && (
        <>
          <h2>The eight pre-registered tests</h2>
          <p className="small">All at 12 months. The corrected p-value (Romano-Wolf) accounts for running eight tests; below 0.05 counts as evidence.</p>
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>Hypothesis</th><th>Estimate (SE)</th><th>p-value</th><th>Corrected p-value</th><th>Result</th></tr></thead>
              <tbody>
                {tests.data.map((t) => (
                  <tr key={t.id}>
                    <td>{t.label}</td>
                    <td className="mono num">{fmt(t.estimate, 3)} ({t.se.toFixed(3)})</td>
                    <td className="mono num">{pfmt(t.p_boot)}</td>
                    <td className="mono num">{pfmt(t.p_rw)}</td>
                    <td>{t.p_rw < 0.05 ? <span className="tag progress">Supported</span> : <span className="tag deferred">Not supported</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="small">"Not supported" means the data can't distinguish the effect from zero. It is not proof that there is no effect.</p>
        </>
      )}

      {rolling.status === "ready" && (
        <>
          <h2>Is the relationship stable over time?</h2>
          <Stability rolling={rolling.data} breaks={v(breaks)} />
        </>
      )}

      {oilRows.length > 0 && (
        <>
          <h2>The oil check</h2>
          <p>After the break test, we fixed three checks and a reading rule in the <a href={repoFile("docs/deviations.md")}>deviations log</a> before
            running them. Verdict by that rule: <strong>{v(oil)!.verdict}</strong>.</p>
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>Version</th><th>Months</th><th>Oil rises: % per 1%</th><th>p-value</th></tr></thead>
              <tbody>
                {irf.status === "ready" && irf.data.S1_primary?.drivers.c_oil && tests.status === "ready" && (() => {
                  const t = tests.data.find((x) => x.id === "P3_c_oil")!;
                  return <tr><td>Full sample (pre-registered)</td><td className="mono num">{t.n}</td><td className="mono num">{fmt(t.estimate, 3)} ({t.se.toFixed(3)})</td><td className="mono num">{pfmt(t.p_boot)}</td></tr>;
                })()}
                {oilRows.map((r) => (
                  <tr key={r.spec}><td>{SPEC_LABEL[r.spec] ?? r.spec}</td><td className="mono num">{r.n}</td>
                    <td className="mono num">{fmt(r.estimate, 3)} ({r.se.toFixed(3)})</td><td className="mono num">{pfmt(r.p_boot)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="small">Energy is also a cost behind food prices, so this does not prove oil has no effect on the industry. It shows the data can't separate an oil effect on soft drinks from general food inflation.</p>
        </>
      )}

      <h2>How this was done</h2>
      <p className="small">
        Local projections with separate responses to price rises and falls, monthly data from the BLS, the World Bank
        and USDA, standard errors robust to changing variance, and a block bootstrap for the corrected p-values. Read the{" "}
        <a href={repoFile("docs/analysis-plan.md")}>analysis plan</a> (fixed before estimation), the{" "}
        <a href={repoFile("docs/deviations.md")}>log of every change to it</a>, and the full{" "}
        <a href={repoFile("research/outputs/RESULTS.md")}>results files</a>.
      </p>
      <p className="small">
        Global commodity prices are not the prices individual companies pay: firms hedge, sign long contracts and buy locally.
      </p>
    </div>
  );
}

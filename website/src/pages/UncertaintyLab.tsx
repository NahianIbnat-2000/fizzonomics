import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { fmt } from "../components/Charts";
import { Label } from "../components/Label";
import { C1, C2, C3, DotWhisker, HBars, LineChart } from "../components/UncertaintyCharts";
import { PAPER, repoFile, useSiteJson } from "../data";

/* The Uncertainty Lab. Two kinds of content, never mixed:
   1. Hypothetical simulations generated in the browser from the visitor's settings (labelled).
   2. Results for the actual study, read from website/public/data/results/precision.json, which
      `python -m fizz.estimate.run_precision` and `python -m fizz.export_site` produce. Nothing is typed in. */

type PTest = {
  test: string; estimate: number; se_hc1: number; n: number; crit_boot_95: number; crit_romano_wolf_95: number;
  ci95_boot_lo: number; ci95_boot_hi: number; equivalence_bound_tost5: number; mde80_normal: number;
  mde80_boot_single: number; mde80_boot_adjusted: number; p_boot_single: number; p_romano_wolf: number;
  p_boot_vs_one?: number | null;
};
type Precision = {
  meta: { run_utc: string; bootstrap: { draws: number; block: number; seed: number }; simulation_seed: number };
  tests: PTest[];
  power_curves: Record<string, { delta: number; power_single: number; power_adjusted: number }[]>;
  sample_length: { stage: string; driver: string; sample_end: string; full_sample: boolean; n: number; b_pos: number; se_hc1: number; mde80_normal: number }[];
  change_frequency: { series: string; label: string; share_changed_stage1_sample: number; months_changed: number; months_stage1_sample: number }[];
  staleness: { true_delta: number; reps: number; share_months_observed_change: number; mean_estimate_true_series: number; mean_estimate_stale_series: number; attenuation_ratio: number }[];
  economic_scale: { test: string; sd_12m_driver_pct: number; sd_13m_outcome_pct: number; effect_of_typical_move_upper95_pct: number; upper95_share_of_outcome_sd: number }[];
};
type Primary = { id: string; p_raw: number; p_boot: number; p_holm: number; p_rw: number }[];
type PaperLabels = Record<string, { ref: string; dest: string; page: number }>;

const NAME: Record<string, { short: string; claim: string }> = {
  P1_c_hfcs42: { short: "P1 Corn syrup rises", claim: "P1" }, P2_c_aluminium: { short: "P2 Aluminium rises", claim: "P2" },
  P3_c_oil: { short: "P3 Crude oil rises", claim: "P3" }, A1_c_hfcs42: { short: "A1 Corn syrup asymmetry", claim: "P1" },
  A2_c_aluminium: { short: "A2 Aluminium asymmetry", claim: "P2" }, A3_c_oil: { short: "A3 Crude oil asymmetry", claim: "A3" },
  S1_ppi_to_cpi: { short: "S1 Producer to shelf", claim: "S1" }, S2_ppi_to_cpi_asym: { short: "S2 Producer to shelf asymmetry", claim: "S2" },
};

/* ---------------- seeded random numbers for the hypothetical simulation (mulberry32 + Box-Muller) */
function rng(seed: number) {
  let a = seed >>> 0;
  const u = () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  return () => Math.sqrt(-2 * Math.log(u() + 1e-12)) * Math.cos(2 * Math.PI * u());
}
const Phi = (z: number) => { const t = 1 / (1 + 0.2316419 * Math.abs(z)); const d = 0.3989423 * Math.exp(-z * z / 2);
  const p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return z > 0 ? 1 - p : p; };

function Slider({ id, label, value, min, max, step, onChange, show, hint }: {
  id: string; label: string; value: number; min: number; max: number; step: number; onChange: (v: number) => void; show: string; hint?: string;
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}: <span className="mono">{show}</span></label>
      <input id={id} type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(+e.target.value)} />
      {hint && <p className="hint">{hint}</p>}
    </div>
  );
}

function Simulator() {
  const [effect, setEffect] = useState(0.1);
  const [n, setN] = useState(200);
  const [tests, setTests] = useState(8);
  const [seed, setSeed] = useState(1);
  const sigma = 1.5;                                   // noise of one observation, in the same units as the effect
  const se = sigma / Math.sqrt(n);
  const studies = 30;
  const sim = useMemo(() => {
    const g = rng(seed * 7919 + n * 31 + Math.round(effect * 1000));
    return Array.from({ length: studies }, (_, i) => {
      const est = effect + se * g();
      return { id: String(i), label: `Study ${i + 1}`, est, lo: est - 1.96 * se, hi: est + 1.96 * se };
    });
  }, [seed, n, effect, se]);
  const sig = sim.filter((s) => s.lo > 0 || s.hi < 0).length;
  const cover = sim.filter((s) => s.lo <= effect && effect <= s.hi).length;
  const power = Phi(effect / se - 1.96) + Phi(-effect / se - 1.96);
  const zB = useMemo(() => { const a = 0.05 / tests; let lo = 0, hi = 10; for (let k = 0; k < 60; k++) { const m = (lo + hi) / 2; (2 * (1 - Phi(m)) > a ? (lo = m) : (hi = m)); } return lo; }, [tests]);
  const powerAdj = Phi(effect / se - zB) + Phi(-effect / se - zB);
  const fwer = 1 - 0.95 ** tests;
  const mde = (1.96 + 0.8416) * se;
  const widthCurve = [25, 50, 100, 200, 300, 400, 600, 800, 1000].map((m) => ({ x: m, y: 2 * 1.96 * sigma / Math.sqrt(m) }));

  return (
    <section className="lab-section" aria-labelledby="sim-h">
      <header><h2 id="sim-h">Play with a pretend study</h2><Label k="simulation" /></header>
      <p>Everything in this section is made up in your browser. Pick a true effect and a sample size, and we run the same study 30 times
        with fresh random noise. Each line is one study's estimate with its 95% confidence interval. The dashed teal line is the truth, which in real research nobody gets to see.</p>
      <div className="sim">
        <div className="panel">
          <Slider id="sim-effect" label="True effect" value={effect} min={0} max={0.5} step={0.01} onChange={setEffect} show={fmt(effect, 2)}
                  hint="Set it to 0 to see false alarms: studies that look significant by luck." />
          <Slider id="sim-n" label="Months of data in each study" value={n} min={25} max={1000} step={25} onChange={setN} show={String(n)}
                  hint="More data, narrower intervals. Halving the width needs four times the data." />
          <Slider id="sim-tests" label="Tests run at the same time" value={tests} min={1} max={20} step={1} onChange={setTests} show={String(tests)}
                  hint="Fizzonomics ran 8 pre-registered tests together." />
          <button className="chip" onClick={() => setSeed((s) => s + 1)}>Run the 30 studies again</button>
        </div>
        <div>
          <div className="stat-row" aria-live="polite">
            <div className="stat"><b>{sig} of {studies}</b><span>studies call the effect significant (5% level)</span></div>
            <div className="stat"><b>{cover} of {studies}</b><span>intervals contain the truth (expect about 95%)</span></div>
            <div className="stat"><b>{Math.round(100 * power)}%</b><span>power of one test: chance of detecting this effect</span></div>
            <div className="stat"><b>{Math.round(100 * powerAdj)}%</b><span>power after correcting for {tests} test{tests > 1 ? "s" : ""}</span></div>
          </div>
          <DotWhisker rows={sim} truth={effect} caption={`Thirty pretend studies: true effect ${fmt(effect, 2)}, ${n} months each`} unit="Estimated effect"
                      estLabel="Estimate" intervalLabel="95% confidence interval" />
        </div>
      </div>
      <div className="callout">
        {effect === 0
          ? <p><strong>Type I error (false alarm).</strong> The true effect is zero, yet about 1 study in 20 looks significant. Run {tests} tests and the chance that at least one gives a false alarm is {Math.round(100 * fwer)}%. That is why the eight Fizzonomics tests were corrected together.</p>
          : power < 0.8
            ? <p><strong>Type II error (missed effect).</strong> The effect is real, but with {n} months this study finds it only {Math.round(100 * power)}% of the time. A non-significant result here does not mean the effect is zero. The smallest effect this design would catch 80% of the time is about {fmt(mde, 2)}.</p>
            : <p><strong>Enough data.</strong> With {n} months the study detects an effect of {fmt(effect, 2)} {Math.round(100 * power)}% of the time. Whether that effect matters is a separate, economic question: statistical significance says nothing about size.</p>}
      </div>
      <LineChart series={[{ key: "w", label: "Interval width", color: C1, points: widthCurve }]} caption="Width of a 95% interval as the sample grows (same pretend noise)"
                 xTitle="Months of data" yTitle="Interval width" xFmt={(v) => String(Math.round(v))} yFmt={(v) => fmt(v, 2)}
                 refX={{ x: n, label: "your setting" }} height={240} />
    </section>
  );
}

export default function UncertaintyLab() {
  const pr = useSiteJson<Precision>("results/precision.json");
  const prim = useSiteJson<Primary>("results/primary_tests.json");
  const labels = useSiteJson<PaperLabels>("results/paper_labels.json");
  const secRef = labels.status === "ready" ? labels.data["sec:precision"] : undefined;
  const [pick, setPick] = useState("P3_c_oil");
  const primRows = prim.status === "ready" ? prim.data : [];

  return (
    <div className="wrap page analytical">
      <p className="eyebrow">The Uncertainty Lab</p>
      <h1>What Can the Data Really Tell Us?</h1>
      <p className="lede">None of the eight pre-registered Fizzonomics tests passed. That could mean commodity prices barely matter for soft drink prices,
        or that the data are too noisy to tell. This lab separates the two.</p>
      <p className="small">"No significant evidence" is not "evidence of no effect" (<a href="https://doi.org/10.1136/bmj.311.7003.485">Altman and Bland, 1995</a>).
        The first part below is a pretend study you can play with. The rest uses the actual Fizzonomics data and is labelled as such.</p>

      <Simulator />

      {pr.status === "loading" && <p className="muted">Measuring the fizz…</p>}
      {pr.status === "missing" && <p className="empty">Precision results appear after the pipeline runs <code>fizz.estimate.run_precision</code>.</p>}
      {pr.status === "ready" && (() => {
        const d = pr.data;
        const T = Object.fromEntries(d.tests.map((t) => [t.test, t]));
        const comm = ["P1_c_hfcs42", "P2_c_aluminium", "P3_c_oil", "A1_c_hfcs42", "A2_c_aluminium", "A3_c_oil"];
        const shelf = ["S1_ppi_to_cpi", "S2_ppi_to_cpi_asym"];
        const row = (k: string) => ({ id: k, label: NAME[k].short, est: T[k].estimate, lo: T[k].ci95_boot_lo, hi: T[k].ci95_boot_hi, zone: T[k].mde80_boot_adjusted });
        const curve = d.power_curves[pick] ?? [];
        const oil = T["P3_c_oil"], s1 = T["S1_ppi_to_cpi"];
        const es = Object.fromEntries(d.economic_scale.map((e) => [e.test, e]));
        const sl = d.sample_length.filter((r) => r.stage === "S1" && r.driver === "c_oil");
        return (
          <>
            <section className="lab-section" aria-labelledby="rule-h">
              <header><h2 id="rule-h">What our data can rule out</h2><Label k="post_analysis" /></header>
              <p>Each line is a pre-registered estimate with its 95% interval. Any value outside the line is ruled out by the data; any value on it is not.
                The shaded box marks effects too small for this study to catch reliably: an effect inside it would be detected less than 80% of the
                time after correcting for the eight tests (the minimum detectable effect).</p>
              <DotWhisker rows={comm.map(row)} caption="Commodity tests: 12-month elasticity of the soft drink PPI, with 95% bootstrap intervals"
                          unit="% change in PPI per 1% commodity change" zoneLabel="Too small to detect reliably (8 tests)" />
              <DotWhisker rows={shelf.map(row)} caption="Producer-to-shelf tests: 12-month elasticity of the carbonated drinks CPI"
                          unit="% change in CPI per 1% PPI change" zoneLabel="Too small to detect reliably (8 tests)" />
              <div className="callout">
                <p><strong>Reading it.</strong> For crude oil, elasticities above {fmt(oil.ci95_boot_hi, 2)} are ruled out, but the design reliably
                  detects only effects of about {fmt(oil.mde80_boot_adjusted, 2)} or more once eight tests are corrected for. A typical
                  {" "}{fmt(es["P3_c_oil"]?.sd_12m_driver_pct, 0)}% oil swing would, at the top of the interval, go with producer prices
                  {" "}{fmt(es["P3_c_oil"]?.effect_of_typical_move_upper95_pct, 1)}% higher, which is {fmt(es["P3_c_oil"]?.upper95_share_of_outcome_sd, 1)} times
                  the typical 13-month PPI change. {(es["P3_c_oil"]?.upper95_share_of_outcome_sd ?? 0) > 1
                    ? <>So the oil null is a null of <em>limited precision</em>: economically large oil associations are not ruled out.</>
                    : <>So the data rule out oil associations larger than a typical PPI swing.</>}</p>
                <p>For the producer-to-shelf link the interval runs from {fmt(s1.ci95_boot_lo, 2)} to {fmt(s1.ci95_boot_hi, 2)}: the data reject neither
                  no pass-through nor complete pass-through (bootstrap p = {fmt(s1.p_boot_vs_one ?? null, 3)} for an elasticity of one).</p>
              </div>
            </section>

            <section className="lab-section" aria-labelledby="power-h">
              <header><h2 id="power-h">How much power did the study have?</h2><Label k="post_analysis" /></header>
              <p>Power is the chance of detecting an effect of a given true size. These curves come from the same block bootstrap used to correct
                the eight tests, so they allow for the overlap of 12-month price changes and for serial dependence.</p>
              <div className="control">
                <label className="control-label" htmlFor="power-test">Test</label>
                <select id="power-test" value={pick} onChange={(e) => setPick(e.target.value)}>
                  {d.tests.map((t) => <option key={t.test} value={t.test}>{NAME[t.test].short}</option>)}
                </select>
              </div>
              <LineChart caption={`Power against true elasticity, ${NAME[pick].short}`} xTitle="True elasticity" yTitle="Power" yMax={1}
                         refY={{ y: 0.8, label: "80% power" }} refX={{ x: T[pick].estimate, label: "estimate" }}
                         series={[{ key: "s", label: "Single test", color: C1, points: curve.map((c) => ({ x: c.delta, y: c.power_single })) },
                                  { key: "a", label: "After 8-test correction", color: C2, points: curve.map((c) => ({ x: c.delta, y: c.power_adjusted })) }]} />
              <p className="small">80% power is reached at {fmt(T[pick].mde80_boot_single, 3)} for a single test and at {fmt(T[pick].mde80_boot_adjusted, 3)} after the correction.
                {" "}<Link to={`/evidence#claim-${NAME[pick].claim}`}>See this test in the Evidence Explorer</Link>.</p>
            </section>

            <section className="lab-section" aria-labelledby="adj-h">
              <header><h2 id="adj-h">One test or eight? Raw and adjusted p-values</h2><Label k="prespecified" /></header>
              <p>Run eight tests and one is quite likely to look striking by chance. The pre-registered plan therefore judges each test against all eight
                (Romano–Wolf). A p-value below 0.05 in the last column would count as significant.</p>
              {primRows.length > 0 && (
                <div className="table-scroll">
                  <table className="data-table">
                    <thead><tr><th>Test</th><th>p, normal</th><th>p, bootstrap (one test)</th><th>p, Holm</th><th>p, Romano–Wolf (8 tests)</th></tr></thead>
                    <tbody>{primRows.map((r) => (
                      <tr key={r.id}><td>{NAME[r.id]?.short ?? r.id}</td>
                        {[r.p_raw, r.p_boot, r.p_holm, r.p_rw].map((v, i) => <td key={i} className="mono num">{v < 0.001 ? "< 0.001" : v.toFixed(3)}{v < 0.05 ? " *" : ""}</td>)}</tr>))}
                    </tbody>
                  </table>
                </div>
              )}
              <p className="small">* below 0.05. The normal p-values rely on standard errors that are too narrow in this setting; the block bootstrap
                critical values are {fmt(Math.min(...d.tests.map((t) => t.crit_boot_95)), 2)} to {fmt(Math.max(...d.tests.map((t) => t.crit_boot_95)), 2)} instead of 1.96,
                and the critical value for eight tests together is {fmt(d.tests[0].crit_romano_wolf_95, 2)}.</p>
            </section>

            <section className="lab-section" aria-labelledby="meas-h">
              <header><h2 id="meas-h">Measurement: prices that rarely change</h2><Label k="descriptive" /></header>
              <p>A test can only learn from months in which the input price moves. Share of months with any price change, February 1995 to October 2025:</p>
              <HBars caption="Share of months in which each price series changes"
                     rows={[...d.change_frequency].sort((a, b) => b.share_changed_stage1_sample - a.share_changed_stage1_sample)
                       .map((r) => ({ label: r.label, value: r.share_changed_stage1_sample }))} />
              <div className="precision-box">
                <h3>What a rarely changing price does to an estimate <Label k="validation" /></h3>
                <p>We let the real monthly maize price stand for a cost that changes every month, built a pretend outcome that follows it, and then
                  recorded the cost only in the months when the actual corn syrup (HFCS-42) price changed. The estimate from the rarely recorded series came out at
                  {" "}{fmt(Math.min(...d.staleness.map((s) => s.attenuation_ratio)), 2)} to {fmt(Math.max(...d.staleness.map((s) => s.attenuation_ratio)), 2)} times
                  the estimate from the true series ({d.staleness[0]?.reps.toLocaleString()} runs each). This shows the mechanism, not its size in the real data: it assumes
                  the true cost moves monthly.</p>
              </div>
            </section>

            <section className="lab-section" aria-labelledby="len-h">
              <header><h2 id="len-h">Would more years of data help?</h2><Label k="exploratory" /></header>
              <p>The same oil model re-estimated on samples ending earlier. The standard error was {fmt(sl[0]?.se_hc1, 3)} with data to {sl[0]?.sample_end},
                {" "}{fmt(sl.find((r) => r.sample_end === "2015-12")?.se_hc1, 3)} with data to 2015 and {fmt(sl.find((r) => r.full_sample)?.se_hc1, 3)} with the full sample.</p>
              <LineChart caption="Standard error of the oil estimate as the sample grows" xTitle="Months in the sample" yTitle="Standard error"
                         xFmt={(v) => String(Math.round(v))} yFmt={(v) => fmt(v, 3)} yMax={Math.max(...sl.map((r) => r.se_hc1)) * 1.1} height={240}
                         series={[{ key: "se", label: "Standard error", color: C3, points: sl.map((r) => ({ x: r.n, y: r.se_hc1 })) }]} />
            </section>

            <p className="small">Method: <a href={repoFile("pipelines/fizz/estimate/run_precision.py")}><code>run_precision.py</code></a>;
              bootstrap {d.meta.bootstrap.draws.toLocaleString()} draws, {d.meta.bootstrap.block}-month blocks, seed {d.meta.bootstrap.seed}.
              {secRef && <> In the paper: <a href={`${PAPER}#nameddest=${secRef.dest}`} target="_blank" rel="noopener">{secRef.ref}</a>.</>}
              {" "}<Link to="/transparency">Why these checks were added after the main results</Link>.</p>
          </>
        );
      })()}
    </div>
  );
}

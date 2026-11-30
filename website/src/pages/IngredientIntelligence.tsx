import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { fmt } from "../components/Charts";
import { Label } from "../components/Label";
import { C1, C2, C3, HBars, LineChart } from "../components/UncertaintyCharts";
import { repoFile, useSiteJson } from "../data";
import type { EvidenceJson } from "./Evidence";

/* Ingredient Intelligence. Descriptive: every value comes from website/public/data/results/ingredients.json, built by
   `python -m fizz.export_site` from the Silver price table and research/ingredients.yaml. Indexing happens here. */

type Series = {
  id: string; label: string; units: string; source: string; note?: string | null; first: string; last: string;
  months_observed: number; months_missing: string[]; changes: number; comparisons: number; share_changed: number | null;
  preliminary_months: string[]; data: [string, number | null][];
};
type Profile = { id: string; name: string; tagline: string; role: string; market: string; data: string; limits: string; research: string;
  evidence: string[]; series: { id: string; label: string; source: string }[] };
type Ingredients = { profiles: Profile[]; series: Record<string, Series>; sources: Record<string, { title: string; url: string }>;
  splice_hfcs55: { ratio: number | null; overlap: string; list_until: string; spot_from: string; rule: string } };

const PALETTE = [C1, C2, C3, "#8B5CC9"];          // validated on white and cream; colours stay with a series while it is selected
const SWEETENERS = ["ers:hfcs42", "ers:hfcs55_list", "ers:hfcs55_spot", "ers:corn_sweetener_ppi", "pinksheet:sugar_us", "pinksheet:sugar_world", "ers:beet_sugar_midwest", "pinksheet:maize"];
const last = <T,>(xs: T[]): T | undefined => xs[xs.length - 1];
const ym = (s: string) => { const [y, m] = s.split("-").map(Number); return y + (m - 1) / 12; };


/* Text with [source] keys turned into links. */
function Cited({ text, sources }: { text: string; sources: Ingredients["sources"] }) {
  const parts = text.split(/(\[[a-z_]+\])/g);
  return <>{parts.map((p, i) => {
    const m = p.match(/^\[([a-z_]+)\]$/);
    if (!m) return <span key={i}>{p}</span>;
    const s = sources[m[1]];
    return s ? <sup key={i}><a href={s.url} title={s.title}>[{Object.keys(sources).indexOf(m[1]) + 1}]</a></sup> : <span key={i}>{p}</span>;
  })}</>;
}

function indexed(s: Series, base: string, from: string): { x: number; y: number | null }[] {
  const b = s.data.find(([p]) => p === base)?.[1];
  return s.data.filter(([p]) => p >= from).map(([p, v]) => ({ x: ym(p), y: v == null || !b ? null : (100 * v) / b }));
}

export default function IngredientIntelligence() {
  const ing = useSiteJson<Ingredients>("results/ingredients.json");
  const ev = useSiteJson<EvidenceJson>("results/evidence.json");
  const [pid, setPid] = useState("corn_syrup");
  const [slots, setSlots] = useState<(string | null)[]>(["ers:hfcs42", "ers:hfcs55_spot", "pinksheet:sugar_us", "pinksheet:maize"]);
  const [base, setBase] = useState("2017-01");
  const [log, setLog] = useState(true);

  const selected = slots.filter(Boolean) as string[];
  const toggle = (id: string) => setSlots((s) => {
    if (s.includes(id)) return s.map((x) => (x === id ? null : x));
    const free = s.indexOf(null);
    return free < 0 ? s : s.map((x, i) => (i === free ? id : x));
  });

  const overlap = useMemo(() => {
    if (ing.status !== "ready") return { from: "1994-01", options: [] as string[] };
    const firsts = selected.map((id) => ing.data.series[id]?.first).filter(Boolean) as string[];
    const lasts = selected.map((id) => ing.data.series[id]?.last).filter(Boolean) as string[];
    const lo = last(firsts.sort()) ?? "1994-01", hi = lasts.sort()[0] ?? "2026-01";
    return { from: lo, options: ["1994-01", "2000-01", "2005-01", "2010-01", "2015-01", "2017-01", "2019-01", "2020-01", "2022-01"].filter((b) => b >= lo && b <= hi) };
  }, [ing, selected]);
  const baseOptions = overlap.options;

  if (ing.status !== "ready") return <div className="wrap page"><p className="eyebrow">Ingredient Intelligence</p><h1>What Goes Into the Can?</h1><p className="muted">{ing.status === "loading" ? "Stocking the pantry…" : "Ingredient data appear after the pipeline exports them."}</p></div>;
  const d = ing.data;
  const p = d.profiles.find((x) => x.id === pid)!;
  const claims = ev.status === "ready" ? ev.data.claims.filter((c) => p.evidence.includes(c.id)) : [];
  const effBase = baseOptions.includes(base) ? base : last(baseOptions) ?? base;
  const profileSeries = p.series.map((s) => d.series[s.id]).filter(Boolean);

  return (
    <div className="wrap page ingredients">
      <p className="eyebrow">Ingredient Intelligence</p>
      <h1>What Goes Into the Can?</h1>
      <p className="lede">The commodities behind a soft drink, how their markets work, and what the available price series can and cannot tell us.
        These are benchmark prices, not what any company pays.</p>
      <p><Label k="descriptive" /></p>

      <div className="control" role="group" aria-label="Choose an ingredient">
        {d.profiles.map((x) => (
          <button key={x.id} className={x.id === pid ? "chip on" : "chip"} aria-pressed={x.id === pid} onClick={() => setPid(x.id)}>{x.name}</button>
        ))}
      </div>

      <article className="profile" aria-labelledby="prof-h">
        <header><h2 id="prof-h">{p.name}</h2><p className="profile-tag">{p.tagline}</p></header>
        <dl className="profile-grid">
          <div><dt>Role in a soft drink</dt><dd><Cited text={p.role} sources={d.sources} /></dd></div>
          <div><dt>How the market works</dt><dd><Cited text={p.market} sources={d.sources} /></dd></div>
          <div><dt>The price series</dt><dd><Cited text={p.data} sources={d.sources} /></dd></div>
          <div><dt>What the series cannot tell us</dt><dd><Cited text={p.limits} sources={d.sources} /></dd></div>
          <div><dt>Fizzonomics findings</dt><dd><Cited text={p.research} sources={d.sources} />
            {claims.map((c) => <div key={c.id} className="small"><Link to={`/evidence#claim-${c.id}`}>{c.hypothesis}: {c.verdict.text}</Link></div>)}</dd></div>
        </dl>
        <div className="table-scroll">
          <table className="data-table">
            <thead><tr><th>Series</th><th>Original units</th><th>Coverage</th><th>Latest value</th><th>Months with a price change</th><th>Missing months</th></tr></thead>
            <tbody>{profileSeries.map((s) => {
              const lastV = [...s.data].reverse().find(([, v]) => v != null);
              return (
                <tr key={s.id}><td>{s.label}</td><td>{s.units}</td><td className="mono">{s.first} to {s.last}</td>
                  <td className="mono num">{lastV ? `${fmt(lastV[1], 2)} (${lastV[0]})` : "n/a"}</td>
                  <td className="mono num">{s.share_changed == null ? "n/a" : `${Math.round(100 * s.share_changed)}% (${s.changes} of ${s.comparisons})`}</td>
                  <td className="mono num">{s.months_missing.length}{s.months_missing.length > 0 && s.months_missing.length <= 6 ? ` (${s.months_missing.join(", ")})` : ""}</td></tr>
              );
            })}</tbody>
          </table>
        </div>
        {pid === "corn_syrup" && d.splice_hfcs55.ratio && (
          <p className="small"><strong>HFCS-55 splice.</strong> {d.splice_hfcs55.rule} Overlap {d.splice_hfcs55.overlap}; ratio {d.splice_hfcs55.ratio.toFixed(3)}.
            The chart below shows the two pieces separately, not the joined series.</p>
        )}
        <LineChart caption={`${p.name}: original prices`} xTitle="Month" yTitle={profileSeries.length === 1 ? profileSeries[0].units : "Original units (differ by series)"}
                   xFmt={(x) => String(Math.floor(x + 1e-6))} yFmt={(v) => fmt(v, v < 10 ? 2 : 0)} height={260} logY={profileSeries.length > 1}
                   series={profileSeries.map((s, i) => ({ key: s.id, label: s.label, color: PALETTE[i % 4], points: s.data.map(([pp, v]) => ({ x: ym(pp), y: v })) }))} />
        {profileSeries.length > 1 && <p className="small">Log scale; each line keeps its own units ({profileSeries.map((s) => s.units).join("; ")}), so compare shapes, not levels.</p>}
      </article>

      <section className="lab-section" aria-labelledby="sw-h">
        <header><h2 id="sw-h">Sweetener comparison</h2><Label k="descriptive" /></header>
        <p>Pick up to four series. Each is indexed to 100 in the base month so that series in different units can be compared by their movements.
          The chart starts in the first month all selected series cover.</p>
        <div className="control" role="group" aria-label="Choose sweetener series (up to four)">
          {SWEETENERS.filter((id) => d.series[id]).map((id) => {
            const on = slots.includes(id);
            return (
              <button key={id} className={on ? "chip on" : "chip"} aria-pressed={on} onClick={() => toggle(id)} disabled={!on && !slots.includes(null)}>
                {on && <i className="key-dot" style={{ background: PALETTE[slots.indexOf(id)], marginRight: 6 }} />}{d.series[id].label}
              </button>
            );
          })}
        </div>
        <div className="control">
          <label className="control-label" htmlFor="sw-base">Base month</label>
          <select id="sw-base" value={effBase} onChange={(e) => setBase(e.target.value)}>
            {baseOptions.map((b) => <option key={b} value={b}>{b}</option>)}
          </select>
          <label className="small"><input type="checkbox" checked={log} onChange={(e) => setLog(e.target.checked)} /> Log scale</label>
        </div>
        {selected.length > 0 && baseOptions.length > 0 ? (
          <LineChart caption={`Sweetener prices, index ${effBase} = 100`} xTitle="Month" yTitle={`Index, ${effBase} = 100`} logY={log} yMin={0}
                     xFmt={(x) => String(Math.floor(x + 1e-6))} yFmt={(v) => fmt(v, 0)}
                     series={slots.map((id, i) => (id ? { key: id, label: d.series[id].label, color: PALETTE[i], points: indexed(d.series[id], effBase, overlap.from) } : null)).filter(Boolean) as never}
                     refY={{ y: 100, label: `${effBase} = 100` }} />
        ) : <p className="empty">The selected series have no month in common.</p>}
        <p className="small">Gaps in a line are months without a published value. HFCS-55 list and spot prices are shown separately; the study's spliced series multiplies
          the list price by {d.splice_hfcs55.ratio?.toFixed(3)} before 2017. Hover over the chart, or focus it and use the arrow keys, for monthly values.</p>
        <h3>How often does each price change?</h3>
        <HBars caption="Share of consecutive months in which the published price changes (whole range of each series)"
               rows={Object.values(d.series).filter((s) => s.share_changed != null).sort((a, b) => (b.share_changed ?? 0) - (a.share_changed ?? 0))
                 .map((s) => ({ label: s.label, value: s.share_changed as number }))} />
        <div className="callout">
          <p><strong>Why HFCS-42 is an imperfect proxy.</strong> HFCS-55, not HFCS-42, is the blend used primarily in soft drinks
            {" "}<Cited text="[fda_hfcs]" sources={d.sources} />. Corn sweeteners are mostly sold on annual contracts <Cited text="[fbn_contracts]" sources={d.sources} />,
            and the HFCS-42 series changes in only {Math.round(100 * (d.series["ers:hfcs42"].share_changed ?? 0))}% of months, so a monthly test has few price
            movements to learn from. A bottler's own sweetener cost depends on its contracts and blends, which no public series records.
            {" "}<Link to="/uncertainty-lab">What a rarely changing price does to an estimate</Link>.</p>
        </div>
      </section>

      <section className="lab-section" aria-labelledby="src-h">
        <header><h2 id="src-h">Sources</h2></header>
        <ol className="small">{Object.entries(d.sources).map(([k, s]) => <li key={k}><a href={s.url}>{s.title}</a></li>)}</ol>
        <p className="small">Data: <a href={repoFile("data/metadata/registry.yaml")}><code>registry.yaml</code></a> (identifiers, licences);
          text: <a href={repoFile("research/ingredients.yaml")}><code>ingredients.yaml</code></a>; code: <a href={repoFile("pipelines/fizz/ingredients.py")}><code>ingredients.py</code></a>.</p>
      </section>
    </div>
  );
}

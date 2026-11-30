import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { fmt } from "../components/Charts";

/* A hypothetical cost-and-price calculator. Nothing here is estimated or taken from company data:
   every input is an assumption the reader can change, and every output is computed in plain view.
   Colours: categorical, checked with the dataviz validator on white (all checks pass). */

type Part = { key: "sweet" | "can" | "energy" | "other"; label: string; color: string; ink: string };
const PARTS: Part[] = [
  { key: "sweet", label: "Sweetener", color: "#2457E6", ink: "#fff" },
  { key: "can", label: "Can", color: "#D9620F", ink: "#211A18" },
  { key: "energy", label: "Energy and freight", color: "#1A9C8C", ink: "#fff" },
  { key: "other", label: "Everything else", color: "#8B5CC9", ink: "#fff" },
];
const MARGIN = { label: "Gross margin", color: "#B08A00", ink: "#211A18" };

type State = {
  price: number;
  cost: Record<Part["key"], number>;              // cents per can, baseline
  share: Record<Part["key"], number>;             // % of the part that moves with its commodity
  shock: Record<Part["key"], number>;             // % change in the commodity price
  passThrough: number;                            // % of the cost change added to the price
  elasticity: number;                             // price elasticity of demand (negative)
};

const DEFAULT: State = {
  price: 50,
  cost: { sweet: 5, can: 10, energy: 4, other: 11 },
  share: { sweet: 100, can: 50, energy: 100, other: 0 },
  shock: { sweet: 0, can: 30, energy: 0, other: 0 },
  passThrough: 100,
  elasticity: -1.2,
};

const PRESETS: [string, Partial<State>][] = [
  ["Aluminium up 30%", { shock: { sweet: 0, can: 30, energy: 0, other: 0 } }],
  ["Corn syrup up 40%", { shock: { sweet: 40, can: 0, energy: 0, other: 0 } }],
  ["Energy doubles", { shock: { sweet: 0, can: 0, energy: 100, other: 0 } }],
  ["Everything up 20%", { shock: { sweet: 20, can: 20, energy: 20, other: 0 } }],
];

function compute(s: State) {
  const keys = PARTS.map((p) => p.key);
  const c0 = keys.reduce((a, k) => a + s.cost[k], 0);
  const dc = Object.fromEntries(keys.map((k) => [k, s.cost[k] * (s.share[k] / 100) * (s.shock[k] / 100)])) as Record<Part["key"], number>;
  const dC = keys.reduce((a, k) => a + dc[k], 0);
  const c1 = c0 + dC;
  const p0 = s.price, dP = (s.passThrough / 100) * dC, p1 = p0 + dP;
  const q = p1 > 0 ? (p1 / p0) ** s.elasticity : 0;           // volume relative to before
  const m0 = p0 - c0, m1 = p1 - c1;
  const gm0 = (m0 / p0) * 100, gm1 = p1 > 0 ? (m1 / p1) * 100 : NaN;
  const profit = m0 > 0 ? (m1 * q) / m0 : NaN;                  // gross profit relative to before
  const keepPct = c0 > 0 ? (p0 / c0) * 100 : NaN;               // pass-through that keeps the margin %
  return { c0, dc, dC, c1, p0, dP, p1, q, m0, m1, gm0, gm1, profit, keepPct };
}

function Field({ id, label, value, min, max, step, unit, onChange, hint }: {
  id: string; label: string; value: number; min: number; max: number; step: number; unit: string;
  onChange: (v: number) => void; hint?: string;
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="field-row">
        <input id={id + "-r"} type="range" min={min} max={max} step={step} value={value}
               onChange={(e) => onChange(+e.target.value)} aria-label={label} />
        <input id={id} type="number" min={min} max={max} step={step} value={value}
               onChange={(e) => e.target.value !== "" && onChange(Math.max(min, Math.min(max, +e.target.value)))} />
        <span className="unit">{unit}</span>
      </div>
      {hint && <p className="hint">{hint}</p>}
    </div>
  );
}

function PriceBar({ title, parts, price }: { title: string; parts: { label: string; value: number; color: string; ink: string }[]; price: number }) {
  const total = parts.reduce((a, p) => a + Math.max(0, p.value), 0) || 1;
  return (
    <div className="pricebar">
      <div className="pricebar-head"><strong>{title}</strong><span className="mono">{price.toFixed(1)}¢ a can</span></div>
      <div className="segbar" role="img"
           aria-label={`${title}: ` + parts.map((p) => `${p.label} ${p.value.toFixed(1)} cents`).join(", ")}>
        {parts.map((p) => {
          const w = (Math.max(0, p.value) / total) * 100;
          return w > 0 ? (
            <div key={p.label} className="seg" style={{ width: `${w}%`, background: p.color, color: p.ink }}
                 title={`${p.label}: ${p.value.toFixed(1)}¢ (${w.toFixed(0)}%)`}>
              {w >= 11 && <span>{w.toFixed(0)}%</span>}
            </div>
          ) : null;
        })}
      </div>
    </div>
  );
}

export default function FizzFactory() {
  const [s, setS] = useState<State>(DEFAULT);
  const r = useMemo(() => compute(s), [s]);
  const set = <K extends keyof State>(k: K, v: State[K]) => setS((o) => ({ ...o, [k]: v }));
  const setIn = (group: "cost" | "share" | "shock", k: Part["key"], v: number) =>
    setS((o) => ({ ...o, [group]: { ...o[group], [k]: v } }));

  const before = [...PARTS.map((p) => ({ label: p.label, value: s.cost[p.key], color: p.color, ink: p.ink })),
    { ...MARGIN, value: r.m0 }];
  const after = [...PARTS.map((p) => ({ label: p.label, value: s.cost[p.key] + r.dc[p.key], color: p.color, ink: p.ink })),
    { ...MARGIN, value: r.m1 }];
  const pct = (x: number) => (x > 0 ? "+" : "") + fmt(x, 1) + "%";

  return (
    <div className="wrap page">
      <p className="eyebrow">Interactive simulator</p>
      <h1>The Fizz Factory</h1>
      <p className="lede">What happens to a can's cost, price, sales and profit when ingredients get expensive? Set the assumptions; every formula is shown.</p>
      <aside className="status-note" role="note">
        <span className="tag">Hypothetical</span>
        <div>
          This is a calculator, not a result. The starting costs are round illustrative numbers, not any company's figures.
          Our estimates found <Link to="/commodity-lab">no detectable pass-through</Link> from commodity prices to soft drink prices, so treat
          the pass-through setting as a "what if".
        </div>
      </aside>

      <div className="presets" role="group" aria-label="Scenarios">
        <span className="control-label">Try</span>
        {PRESETS.map(([name, patch]) => (
          <button key={name} className="chip" onClick={() => setS((o) => ({ ...o, ...patch }))}>{name}</button>
        ))}
        <button className="chip" onClick={() => setS(DEFAULT)}>Reset</button>
      </div>

      <div className="factory">
        <section className="panel" aria-labelledby="inputs-h">
          <h2 id="inputs-h">Assumptions</h2>
          <h3>Commodity price changes</h3>
          {PARTS.filter((p) => p.key !== "other").map((p) => (
            <Field key={p.key} id={`shock-${p.key}`} label={p.key === "sweet" ? "Corn syrup price" : p.key === "can" ? "Aluminium price" : "Energy price"}
                   value={s.shock[p.key]} min={-50} max={150} step={5} unit="%" onChange={(v) => setIn("shock", p.key, v)} />
          ))}
          <h3>How the company responds</h3>
          <Field id="pt" label="Pass-through to price" value={s.passThrough} min={0} max={200} step={5} unit="%"
                 onChange={(v) => set("passThrough", v)}
                 hint={`100% adds the cost increase to the price, cent for cent. Keeping the margin percentage unchanged needs ${r.keepPct.toFixed(0)}%.`} />
          <Field id="el" label="Price elasticity of demand" value={s.elasticity} min={-3} max={0} step={0.1} unit=""
                 onChange={(v) => set("elasticity", v)}
                 hint="A 1% higher price changes sales by this many %. Illustrative; not estimated here." />
          <details className="advanced">
            <summary>Starting costs and exposure (cents per can)</summary>
            <Field id="price" label="Starting price to retailers" value={s.price} min={20} max={120} step={1} unit="¢" onChange={(v) => set("price", v)} />
            {PARTS.map((p) => (
              <Field key={p.key} id={`cost-${p.key}`} label={`${p.label} cost`} value={s.cost[p.key]} min={0} max={60} step={0.5} unit="¢"
                     onChange={(v) => setIn("cost", p.key, v)} />
            ))}
            {PARTS.filter((p) => p.key !== "other").map((p) => (
              <Field key={p.key} id={`share-${p.key}`} label={`Share of ${p.label.toLowerCase()} cost that moves with its commodity`}
                     value={s.share[p.key]} min={0} max={100} step={5} unit="%" onChange={(v) => setIn("share", p.key, v)}
                     hint={p.key === "can" ? "A can's price also covers making and shipping it, which don't track aluminium." : undefined} />
            ))}
          </details>
        </section>

        <section className="panel" aria-labelledby="out-h" aria-live="polite">
          <h2 id="out-h">What happens</h2>
          <dl className="stats outputs">
            <div className="stat"><dt>Cost per can</dt><dd className="mono">{r.c1.toFixed(1)}¢ <small>{pct((r.dC / r.c0) * 100)}</small></dd></div>
            <div className="stat"><dt>Price per can</dt><dd className="mono">{r.p1.toFixed(1)}¢ <small>{pct((r.dP / r.p0) * 100)}</small></dd></div>
            <div className="stat"><dt>Gross margin</dt><dd className="mono">{isNaN(r.gm1) ? "n/a" : r.gm1.toFixed(1) + "%"} <small>was {r.gm0.toFixed(1)}%</small></dd></div>
            <div className="stat"><dt>Cans sold</dt><dd className="mono">{pct((r.q - 1) * 100)}</dd></div>
            <div className="stat"><dt>Gross profit</dt><dd className="mono">{isNaN(r.profit) ? "n/a" : pct((r.profit - 1) * 100)}</dd></div>
          </dl>
          {r.m1 < 0 && <p className="empty">The company now loses money on every can: costs exceed the price.</p>}

          <h3>Where each cent of the price goes</h3>
          <div className="legend" aria-hidden="true">
            {[...PARTS, MARGIN].map((p) => <span key={p.label}><i className="key-rect" style={{ background: p.color }} />{p.label}</span>)}
          </div>
          <PriceBar title="Before" parts={before} price={r.p0} />
          <PriceBar title="After" parts={after} price={r.p1} />
          <details className="table-view">
            <summary>Show the numbers as a table</summary>
            <table className="data-table">
              <thead><tr><th>Part</th><th>Before (¢)</th><th>After (¢)</th></tr></thead>
              <tbody>
                {before.map((b, i) => <tr key={b.label}><td>{b.label}</td><td className="mono num">{b.value.toFixed(2)}</td><td className="mono num">{after[i].value.toFixed(2)}</td></tr>)}
                <tr><td><strong>Price</strong></td><td className="mono num">{r.p0.toFixed(2)}</td><td className="mono num">{r.p1.toFixed(2)}</td></tr>
              </tbody>
            </table>
          </details>

          <h3>The formulas, with your numbers</h3>
          <ol className="formulas mono">
            {PARTS.filter((p) => p.key !== "other").map((p) => (
              <li key={p.key}>Δ{p.label.split(" ")[0].toLowerCase()} = {s.cost[p.key]}¢ × {s.share[p.key]}% × {s.shock[p.key]}% = {r.dc[p.key].toFixed(2)}¢</li>
            ))}
            <li>Δcost = sum of the above = {r.dC.toFixed(2)}¢; new cost = {r.c0.toFixed(2)} + {r.dC.toFixed(2)} = {r.c1.toFixed(2)}¢</li>
            <li>Δprice = pass-through × Δcost = {s.passThrough}% × {r.dC.toFixed(2)} = {r.dP.toFixed(2)}¢; new price = {r.p1.toFixed(2)}¢</li>
            <li>sales after / before = (new price / old price)^elasticity = ({r.p1.toFixed(2)} / {r.p0.toFixed(2)})^{s.elasticity} = {r.q.toFixed(3)}</li>
            <li>gross margin = (price − cost) / price = ({r.p1.toFixed(2)} − {r.c1.toFixed(2)}) / {r.p1.toFixed(2)} = {isNaN(r.gm1) ? "n/a" : r.gm1.toFixed(1) + "%"}</li>
            <li>gross profit after / before = (margin per can × sales) after / before = ({r.m1.toFixed(2)} × {r.q.toFixed(3)}) / {r.m0.toFixed(2)} = {isNaN(r.profit) ? "n/a" : r.profit.toFixed(3)}</li>
            <li>pass-through that keeps the margin % = old price / old cost = {r.p0.toFixed(1)} / {r.c0.toFixed(1)} = {r.keepPct.toFixed(0)}%</li>
          </ol>
        </section>
      </div>

      <h2>What this shows</h2>
      <p>
        Passing a cost increase on cent for cent (100%) keeps the profit per can the same but lowers the margin percentage, because the
        same profit sits on a higher price. To keep the percentage, a firm has to raise prices by more than its costs went up. That is one way to
        read what the <Link to="/market-terminal">Market Terminal</Link> found after 2020: most companies' gross margin percentages stayed roughly flat while
        prices rose. If their costs per can rose too, flat percentages mean their profit per can grew in cents.
      </p>
      <p className="small">Model: constant-elasticity demand, one product, no competitors reacting, costs per can fixed apart from the commodity shocks. Real firms hedge and sign long contracts, so their costs move later and less than market prices.</p>
    </div>
  );
}

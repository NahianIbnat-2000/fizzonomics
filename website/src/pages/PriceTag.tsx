import { useMemo, useState } from "react";
import { Label } from "../components/Label";
import { C1, C2, C3, LineChart } from "../components/UncertaintyCharts";
import { repoFile, useSiteJson } from "../data";

/* The Price Tag (beverage affordability). Descriptive. Data: website/public/data/results/affordability.json, built by
   pipelines/fizz/affordability.py from BLS series in the Silver table. Formulas follow affordability.receipt(). */

type Monthly = Record<string, number>;
type Item = { series: string; label: string; data: Monthly; first: string | null; last: string | null; definition?: string; litres?: number; unit?: string };
type Afford = { products: Record<string, Item>; earnings: Record<string, Item>; indexes: Record<string, Item>;
  missing_series: string[]; ready: { prices: boolean; earnings: boolean } };

const last = <T,>(xs: T[]): T | undefined => xs[xs.length - 1];
const ym = (s: string) => { const [y, m] = s.split("-").map(Number); return y + (m - 1) / 12; };
const money = (v: number | null | undefined) => (v == null ? "n/a" : `$${v.toFixed(2)}`);
const pct = (v: number | null | undefined) => (v == null ? "n/a" : `${v >= 0 ? "+" : "−"}${Math.abs(100 * v).toFixed(1)}%`);
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const nice = (s: string) => `${MONTHS[+s.slice(5, 7) - 1]} ${s.slice(0, 4)}`;

export function receipt(p0: number, p1: number, i0?: number, i1?: number, w0?: number, w1?: number, litres?: number) {
  const r: Record<string, number> = { nominal_change: p1 / p0 - 1, nominal_diff: p1 - p0 };
  if (i0 && i1) Object.assign(r, { real_price_1: (p1 * i0) / i1, real_change: p1 / i1 / (p0 / i0) - 1 });
  if (w0 && w1) Object.assign(r, { minutes_0: (60 * p0) / w0, minutes_1: (60 * p1) / w1, units_0: w0 / p0, units_1: w1 / p1, wage_change: p1 / w1 / (p0 / w0) - 1 });
  if (litres) Object.assign(r, { litre_0: p0 / litres, litre_1: p1 / litres });
  return r;
}

/* Draws the receipt on a canvas and downloads it as a PNG (no external libraries). */
function saveReceipt(lines: [string, string][], title: string, sourceLine: string) {
  const W = 720, lh = 30, H = 130 + lines.length * lh + 90;
  const c = document.createElement("canvas");
  c.width = W * 2; c.height = H * 2;
  const g = c.getContext("2d")!;
  g.scale(2, 2);
  g.fillStyle = "#FFFDF6"; g.fillRect(0, 0, W, H);
  g.fillStyle = "#211A18"; g.textBaseline = "middle";
  g.font = "700 26px 'IBM Plex Mono', monospace"; g.textAlign = "center"; g.fillText("FIZZONOMICS", W / 2, 40);
  g.font = "16px 'IBM Plex Mono', monospace"; g.fillText(title, W / 2, 72);
  g.setLineDash([6, 6]); g.beginPath(); g.moveTo(30, 96); g.lineTo(W - 30, 96); g.stroke();
  lines.forEach(([k, v], i) => {
    const y = 124 + i * lh;
    g.textAlign = "left"; g.fillText(k, 40, y);
    g.textAlign = "right"; g.fillText(v, W - 40, y);
  });
  g.beginPath(); g.moveTo(30, 124 + lines.length * lh); g.lineTo(W - 30, 124 + lines.length * lh); g.stroke();
  g.font = "12px 'IBM Plex Mono', monospace"; g.textAlign = "center";
  g.fillText(sourceLine, W / 2, H - 48);
  g.fillText("U.S. Bureau of Labor Statistics. Averages, not any one household.", W / 2, H - 28);
  const a = document.createElement("a");
  a.href = c.toDataURL("image/png"); a.download = "fizzonomics-economic-receipt.png"; a.click();
}

export default function PriceTag() {
  const af = useSiteJson<Afford>("results/affordability.json");
  const [prod, setProd] = useState("all_2l");
  const [idx, setIdx] = useState("cpi_all");
  const [earn, setEarn] = useState("ahe_all");
  const [real, setReal] = useState(false);
  const [m0, setM0] = useState<string | null>(null);
  const [m1, setM1] = useState<string | null>(null);

  const ready = af.status === "ready";
  const P = ready ? af.data.products[prod] : null;
  const months = useMemo(() => (P ? Object.keys(P.data).sort() : []), [P]);
  const a = m0 && months.includes(m0) ? m0 : months.find((m) => m.endsWith(last(months)?.slice(4) ?? "")) ?? months[0];
  const b = m1 && months.includes(m1) ? m1 : last(months);

  if (!ready || !P || !a || !b) return <div className="wrap page"><p className="eyebrow">The Price Tag</p><h1>Has Soda Become Harder to Afford?</h1><p className="muted">{af.status === "missing" ? "Affordability data appear after the pipeline exports them." : "Ringing up the prices…"}</p></div>;
  const d = af.data;
  const I = d.indexes[idx], E = d.earnings[earn];
  const hasEarn = Object.keys(E.data).length > 0;
  const r = receipt(P.data[a], P.data[b], I.data[a], I.data[b], hasEarn ? E.data[a] : undefined, hasEarn ? E.data[b] : undefined, P.litres);
  const lines: [string, string][] = [
    [`Price, ${nice(a)}`, money(P.data[a])], [`Price, ${nice(b)}`, money(P.data[b])],
    ["Nominal change", `${money(r.nominal_diff)} (${pct(r.nominal_change)})`],
    [`Later price in ${nice(a)} dollars`, r.real_price_1 != null ? money(r.real_price_1) : "n/a"],
    [`Real change (${I.label})`, pct(r.real_change)],
    ["Per litre, then and now", P.litres ? `${money(r.litre_0)} / ${money(r.litre_1)}` : "n/a"],
    ["Work time, then", r.minutes_0 != null ? `${r.minutes_0.toFixed(1)} min` : "awaiting earnings data"],
    ["Work time, now", r.minutes_1 != null ? `${r.minutes_1.toFixed(1)} min` : "awaiting earnings data"],
    ["Units per hour of pay, then / now", r.units_0 != null ? `${r.units_0.toFixed(1)} / ${r.units_1.toFixed(1)}` : "awaiting earnings data"],
  ];
  const chartPts = months.map((m) => {
    const v = P.data[m];
    const iv = I.data[m], ib = I.data[b];
    return { x: ym(m), y: real ? (iv && ib ? (v * ib) / iv : null) : v };
  });
  const minutes = hasEarn ? months.map((m) => ({ x: ym(m), y: E.data[m] ? (60 * P.data[m]) / E.data[m] : null })) : [];
  const lastShared = Object.keys(d.products.all_2l.data).filter((m) => d.products.can_12oz.data[m]).sort().slice(-1)[0];

  return (
    <div className="wrap page pricetag">
      <p className="eyebrow">The Price Tag</p>
      <h1>Has Soda Become Harder to Afford?</h1>
      <p className="lede">Average US shelf prices of soft drinks, adjusted for general inflation and, where earnings data are loaded, for average pay.</p>
      <p><Label k="descriptive" /></p>
      {!d.ready.earnings && (
        <p className="callout">Earnings series ({d.missing_series.filter((s) => s.startsWith("CEU")).join(", ")}) are registered but not yet downloaded, so work-time
          figures are not shown. Nominal and inflation-adjusted prices use published BLS data.</p>
      )}

      <div className="sim">
        <div className="panel">
          <div className="field"><label htmlFor="pt-prod">Product</label>
            <select id="pt-prod" value={prod} onChange={(e) => { setProd(e.target.value); setM0(null); setM1(null); }}>
              {Object.entries(d.products).filter(([, v]) => Object.keys(v.data).length).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
            </select>
            <p className="hint">{P.definition}</p></div>
          <div className="field"><label htmlFor="pt-a">Earlier month</label>
            <select id="pt-a" value={a} onChange={(e) => setM0(e.target.value)}>{months.map((m) => <option key={m} value={m}>{nice(m)}</option>)}</select></div>
          <div className="field"><label htmlFor="pt-b">Later month</label>
            <select id="pt-b" value={b} onChange={(e) => setM1(e.target.value)}>{months.map((m) => <option key={m} value={m}>{nice(m)}</option>)}</select>
            <p className="hint">Prices are not seasonally adjusted, so comparing the same calendar month avoids seasonal effects.</p></div>
          <div className="field"><label htmlFor="pt-idx">Inflation benchmark</label>
            <select id="pt-idx" value={idx} onChange={(e) => setIdx(e.target.value)}>{Object.entries(d.indexes).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}</select></div>
          <div className="field"><label htmlFor="pt-earn">Earnings benchmark</label>
            <select id="pt-earn" value={earn} onChange={(e) => setEarn(e.target.value)} disabled={!d.ready.earnings}>
              {Object.entries(d.earnings).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}</select></div>
        </div>
        <figure className="receipt" aria-label="Economic receipt">
          <div className="receipt-head"><b>FIZZONOMICS</b><span>Economic receipt</span><span>{P.label}</span></div>
          <dl>{lines.map(([k, v]) => <div key={k}><dt>{k}</dt><dd className="mono">{v}</dd></div>)}</dl>
          <p className="receipt-foot">Sources: BLS {P.series}; {I.series}{hasEarn ? `; ${E.series}` : ""}. Observation months {a} and {b}.
            Averages for the US, not any one household.</p>
          <button className="chip" onClick={() => saveReceipt(lines, `${P.label}, ${nice(a)} vs ${nice(b)}`, `Series ${P.series}, ${I.series}${hasEarn ? `, ${E.series}` : ""}; months ${a} and ${b}`)}>Save receipt as image</button>
        </figure>
      </div>

      <div className="control" role="group" aria-label="Price measure">
        <button className={!real ? "chip on" : "chip"} aria-pressed={!real} onClick={() => setReal(false)}>Nominal dollars</button>
        <button className={real ? "chip on" : "chip"} aria-pressed={real} onClick={() => setReal(true)}>In {nice(b)} dollars</button>
      </div>
      <LineChart caption={`${P.label}, ${real ? `in ${nice(b)} dollars (${I.label})` : "nominal dollars"}`} xTitle="Month" yTitle={`US dollars ${P.unit}`}
                 xFmt={(x) => String(Math.floor(x + 1e-6))} yFmt={(v) => `$${v.toFixed(2)}`} yMin={0}
                 series={[{ key: "p", label: real ? "Inflation-adjusted price" : "Average price", color: real ? C2 : C1, points: chartPts }]}
                 refX={{ x: ym(a), label: "earlier month" }} height={260} />
      {hasEarn && (
        <LineChart caption={`Minutes of work to buy one ${P.label.toLowerCase()} (${E.label})`} xTitle="Month" yTitle="Minutes" yMin={0}
                   xFmt={(x) => String(Math.floor(x + 1e-6))} yFmt={(v) => v.toFixed(1)} height={240}
                   series={[{ key: "m", label: "Minutes of work", color: C3, points: minutes }]} />
      )}

      {lastShared && (
        <section className="lab-section" aria-labelledby="size-h">
          <header><h2 id="size-h">Bottle or can? Price per litre</h2></header>
          <p>{nice(lastShared)}: a 2-litre bottle averaged {money(d.products.all_2l.data[lastShared] / 2)} per litre, and soft drinks in 12-packs of cans
            {" "}{money(d.products.can_12oz.data[lastShared] / (d.products.can_12oz.litres ?? 1))} per litre. Different package types, brands and store mixes sit
            behind each average, so the gap is not a price for the same drink.</p>
        </section>
      )}

      <section className="lab-section" aria-labelledby="how-h">
        <header><h2 id="how-h">How the numbers are calculated</h2></header>
        <ul className="formulas">
          <li>Nominal change = later price / earlier price − 1</li>
          <li>Later price in earlier dollars = later price × index(earlier) / index(later)</li>
          <li>Real change = (later price / index later) / (earlier price / index earlier) − 1</li>
          <li>Minutes of work = 60 × price / average hourly earnings</li>
          <li>Price per litre = price / litres (12 oz = 0.355 litres)</li>
        </ul>
        <p className="small">Average hourly earnings describe the average worker on private payrolls, before taxes and without benefits; affordability for a particular
          household depends on its own income. Products with different BLS definitions (all soft drinks, nondiet cola) are never joined into one series.
          Code: <a href={repoFile("pipelines/fizz/affordability.py")}><code>affordability.py</code></a>.</p>
      </section>
    </div>
  );
}

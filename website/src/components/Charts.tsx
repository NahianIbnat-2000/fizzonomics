import { useEffect, useMemo, useRef, useState } from "react";

/* Hand-built SVG charts. Colours: rises = brand blue, falls = a darker brand orange
   (#D9620F, checked >= 3:1 on cream and white; the lighter brand orange fails 3:1). */
export const C_RISE = "#2457E6";
export const C_FALL = "#D9620F";
const INK = "#211A18";
const INK2 = "#5a4f49";
const GRID = "#E8DCC2";

function useWidth<T extends HTMLElement>(fallback = 720) {
  const ref = useRef<T>(null);
  const [w, setW] = useState(fallback);
  useEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver(([e]) => setW(Math.max(280, Math.round(e.contentRect.width))));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w] as const;
}

function niceTicks(lo: number, hi: number, n = 5): number[] {
  const span = hi - lo || 1;
  const raw = span / n;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= n + 1) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10));
  return out;
}

export const fmt = (v: number | null | undefined, d = 2) => {
  if (v == null || Number.isNaN(v)) return "n/a";
  const t = Math.abs(v).toFixed(d);
  return (v < 0 && Number(t) !== 0 ? "−" : "") + t;   // no "−0.000" for values that round to zero
};

export type Series = {
  key: string;
  label: string;
  short?: string;                          // end-of-line direct label
  color: string;
  points: { x: number; y: number | null; lo: number | null; hi: number | null }[];
};

type Props = {
  series: Series[];
  xLabel: (x: number) => string;          // tooltip / table label for an x value
  xTicks: number[];
  xTickLabel: (x: number) => string;
  yTitle: string;
  height?: number;
  caption: string;                         // accessible name
  tableHeaders: [string, ...string[]];
};

/** Line chart with pointwise interval washes, a zero line, a crosshair tooltip and a table view. */
export function BandChart({ series, xLabel, xTicks, xTickLabel, yTitle, height = 340, caption, tableHeaders }: Props) {
  const [wrapRef, W] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const xs = useMemo(() => Array.from(new Set(series.flatMap((s) => s.points.map((p) => p.x)))).sort((a, b) => a - b), [series]);
  const M = { l: 56, r: W < 520 ? 12 : 64, t: 14, b: 36 };
  const iw = W - M.l - M.r, ih = height - M.t - M.b;
  const vals = series.flatMap((s) => s.points.flatMap((p) => [p.lo, p.hi, p.y])).filter((v): v is number => v != null);
  const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
  const pad = (hi - lo) * 0.06 || 0.1;
  const yt = niceTicks(lo - pad, hi + pad);
  const y0 = Math.min(yt[0], lo - pad), y1 = Math.max(yt[yt.length - 1], hi + pad);
  const X = (x: number) => M.l + ((x - xs[0]) / (xs[xs.length - 1] - xs[0] || 1)) * iw;
  const Y = (v: number) => M.t + (1 - (v - y0) / (y1 - y0)) * ih;
  const path = (pts: [number, number][]) => pts.map(([a, b], i) => `${i ? "L" : "M"}${a.toFixed(1)},${b.toFixed(1)}`).join("");

  const nearest = (px: number) => {
    let best = xs[0], d = Infinity;
    for (const x of xs) { const dd = Math.abs(X(x) - px); if (dd < d) { d = dd; best = x; } }
    return best;
  };
  const onMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    setHover(nearest(e.clientX - r.left));
  };
  const onKey = (e: React.KeyboardEvent<SVGSVGElement>) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    e.preventDefault();
    const i = hover == null ? 0 : xs.indexOf(hover) + (e.key === "ArrowRight" ? 1 : -1);
    setHover(xs[Math.max(0, Math.min(xs.length - 1, i))]);
  };
  const at = (s: Series, x: number) => s.points.find((p) => p.x === x);
  const tipLeft = hover == null ? 0 : Math.min(Math.max(X(hover) + 12, 0), W - 230);

  return (
    <figure className="chart" ref={wrapRef}>
      <div className="legend" aria-hidden="true">
        {series.map((s) => (
          <span key={s.key}><i className="key-line" style={{ background: s.color }} />{s.label}</span>
        ))}
        <span><i className="key-band" />95% pointwise interval</span>
      </div>
      <div className="chart-area">
        <svg width={W} height={height} role="img" aria-label={caption} tabIndex={0}
             onPointerMove={onMove} onPointerLeave={() => setHover(null)} onKeyDown={onKey}
             onFocus={() => hover == null && setHover(xs[0])} onBlur={() => setHover(null)}>
          {yt.map((v) => (
            <g key={v}>
              <line x1={M.l} x2={W - M.r} y1={Y(v)} y2={Y(v)} stroke={v === 0 ? INK2 : GRID} strokeWidth={1} />
              <text x={M.l - 8} y={Y(v)} dy="0.32em" textAnchor="end" className="tick">{fmt(v, Math.abs(yt[1] - yt[0]) < 0.1 ? 2 : 1)}</text>
            </g>
          ))}
          {xTicks.map((x) => (
            <text key={x} x={X(x)} y={height - M.b + 20} textAnchor="middle" className="tick">{xTickLabel(x)}</text>
          ))}
          <text x={14} y={M.t + ih / 2} transform={`rotate(-90 14 ${M.t + ih / 2})`} textAnchor="middle" className="axis-title">{yTitle}</text>
          {series.map((s) => {
            const b = s.points.filter((p) => p.lo != null && p.hi != null);
            const d = path(b.map((p) => [X(p.x), Y(p.hi!)])) + b.slice().reverse().map((p) => `L${X(p.x).toFixed(1)},${Y(p.lo!).toFixed(1)}`).join("") + "Z";
            return <path key={s.key + "b"} d={d} fill={s.color} opacity={0.1} />;
          })}
          {series.map((s) => {
            const pts = s.points.filter((p) => p.y != null);
            const last = pts[pts.length - 1];
            return (
              <g key={s.key}>
                <path d={path(pts.map((p) => [X(p.x), Y(p.y!)]))} fill="none" stroke={s.color} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
                {W >= 520 && last && <text x={X(last.x) + 8} y={Y(last.y!)} dy="0.32em" className="end-label">{s.short ?? s.label}</text>}
              </g>
            );
          })}
          {hover != null && (
            <g>
              <line x1={X(hover)} x2={X(hover)} y1={M.t} y2={M.t + ih} stroke={INK} strokeWidth={1} />
              {series.map((s) => {
                const p = at(s, hover);
                return p?.y != null ? <circle key={s.key} cx={X(hover)} cy={Y(p.y)} r={4.5} fill={s.color} stroke="#fff" strokeWidth={2} /> : null;
              })}
            </g>
          )}
        </svg>
        {hover != null && (
          <div className="tip" style={{ left: tipLeft }} role="status">
            <div className="tip-x">{xLabel(hover)}</div>
            {series.map((s) => {
              const p = at(s, hover);
              return (
                <div key={s.key} className="tip-row">
                  <i className="key-line" style={{ background: s.color }} />
                  <strong className="mono">{fmt(p?.y ?? null, 3)}</strong>
                  <span className="muted mono"> ({fmt(p?.lo ?? null, 2)} to {fmt(p?.hi ?? null, 2)})</span>
                  <span className="tip-label">{s.label}</span>
                </div>
              );
            })}
          </div>
        )}
      </div>
      <figcaption className="small">Hover, or focus the chart and use the arrow keys, to read values.</figcaption>
      <details className="table-view">
        <summary>Show the numbers as a table</summary>
        <div className="table-scroll">
          <table className="data-table">
            <thead><tr>{tableHeaders.map((h) => <th key={h}>{h}</th>)}</tr></thead>
            <tbody>
              {xs.map((x) => (
                <tr key={x}>
                  <td className="mono">{xLabel(x)}</td>
                  {series.map((s) => {
                    const p = at(s, x);
                    return <td key={s.key} className="mono num">{fmt(p?.y ?? null, 3)} <span className="muted">({fmt(p?.lo ?? null, 2)} to {fmt(p?.hi ?? null, 2)})</span></td>;
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}

/** Horizontal bars around zero (polarity: blue above zero, orange below), value at each bar tip,
    per-bar hover/focus tooltip and a table view. */
export function DivergingBars({ rows, unit, caption, tableHeaders }: {
  rows: { key: string; label: string; sub?: string; value: number; detail?: string }[];
  unit: string; caption: string; tableHeaders: [string, string, string];
}) {
  const [wrapRef, W] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<string | null>(null);
  const narrow = W < 520;                                   // phones: names sit above the bars
  const bar = 22, gap = 14, lab = narrow ? 18 : 0, labelW = narrow ? 0 : 190, M = { t: 8, b: 26, r: 52 };
  const row = bar + gap + lab;
  const H = M.t + rows.length * row + M.b;
  const maxAbs = Math.max(...rows.map((r) => Math.abs(r.value)), 1e-6) * 1.2;   // room for value labels
  const ticks = niceTicks(-maxAbs, maxAbs, 4);
  const lo = Math.min(-maxAbs, ticks[0]), hi = Math.max(maxAbs, ticks[ticks.length - 1]);
  const x0 = narrow ? 34 : labelW + 24, x1 = W - M.r;
  const X = (v: number) => x0 + ((v - lo) / (hi - lo)) * (x1 - x0);
  const bp = (y: number, v: number) => {                      // square at zero, 4px rounded data end
    const a = X(0), b = X(v), r = Math.min(4, Math.abs(b - a));
    if (v >= 0) return `M${a},${y}H${b - r}Q${b},${y} ${b},${y + r}V${y + bar - r}Q${b},${y + bar} ${b - r},${y + bar}H${a}Z`;
    return `M${a},${y}H${b + r}Q${b},${y} ${b},${y + r}V${y + bar - r}Q${b},${y + bar} ${b + r},${y + bar}H${a}Z`;
  };
  const h = rows.find((r) => r.key === hover);
  const hy = h ? M.t + rows.indexOf(h) * row + lab : 0;
  return (
    <figure className="chart" ref={wrapRef}>
      <div className="chart-area">
        <svg width={W} height={H} role="group" aria-label={caption}>
          {ticks.map((t) => (
            <g key={t}>
              <line x1={X(t)} x2={X(t)} y1={M.t} y2={H - M.b} stroke={t === 0 ? INK2 : GRID} strokeWidth={1} />
              <text x={X(t)} y={H - 8} textAnchor="middle" className="tick">{fmt(t, 0)}</text>
            </g>
          ))}
          {rows.map((r, i) => {
            const y = M.t + i * row + lab;
            const pos = r.value >= 0;
            return (
              <g key={r.key} tabIndex={0} role="button" aria-label={`${r.label}: ${fmt(r.value, 1)} ${unit}`}
                 onPointerEnter={() => setHover(r.key)} onPointerLeave={() => setHover(null)}
                 onFocus={() => setHover(r.key)} onBlur={() => setHover(null)}>
                <rect x={0} y={y - gap / 2 - lab} width={W} height={row} fill="transparent" />
                {narrow
                  ? <text x={4} y={y - 6} className="bar-label">{r.label}</text>
                  : <text x={labelW} y={y + bar / 2} dy="0.32em" textAnchor="end" className="bar-label">{r.label}</text>}
                <path d={bp(y, r.value)} fill={pos ? C_RISE : C_FALL} opacity={hover && hover !== r.key ? 0.55 : 1} />
                <text x={X(r.value) + (pos ? 6 : -6)} y={y + bar / 2} dy="0.32em" textAnchor={pos ? "start" : "end"} className="bar-value">
                  {(r.value > 0 ? "+" : "") + fmt(r.value, 1)}
                </text>
              </g>
            );
          })}
        </svg>
        {h && (
          <div className="tip" style={{ left: Math.min(X(h.value) + 10, W - 230), top: hy + bar + 4 }} role="status">
            <div className="tip-x">{h.label}{h.sub ? ` · ${h.sub}` : ""}</div>
            <div><strong className="mono">{(h.value > 0 ? "+" : "") + fmt(h.value, 2)}</strong> {unit}</div>
            {h.detail && <div className="muted">{h.detail}</div>}
          </div>
        )}
      </div>
      <details className="table-view">
        <summary>Show the numbers as a table</summary>
        <table className="data-table">
          <thead><tr>{tableHeaders.map((t) => <th key={t}>{t}</th>)}</tr></thead>
          <tbody>{rows.map((r) => <tr key={r.key}><td>{r.label}{r.sub ? ` (${r.sub})` : ""}</td><td className="mono num">{fmt(r.value, 2)}</td><td className="small">{r.detail}</td></tr>)}</tbody>
        </table>
      </details>
    </figure>
  );
}

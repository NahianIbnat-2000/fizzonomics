import { useMemo, useRef, useState } from "react";
import { fmt } from "./Charts";

/* Charts for the Uncertainty Lab. Palette (checked with the dataviz validator on cream #FFF5DF, all checks pass):
   blue #2457E6, dark orange #D9620F, teal #1A9C8C. Text stays in ink colours; every chart has a table view. */
export const C1 = "#2457E6";
export const C2 = "#D9620F";
export const C3 = "#1A9C8C";
const INK = "#211A18";
const INK2 = "#5a4f49";
const GRID = "#E8DCC2";
const ZONE = "#EFE6D2";

function useWidth(fallback = 720) {
  const ref = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(fallback);
  const ro = useMemo(() => (typeof ResizeObserver === "undefined" ? null : new ResizeObserver(([e]) => setW(Math.max(280, Math.round(e.contentRect.width))))), []);
  const setRef = (el: HTMLDivElement | null) => {
    if (ref.current && ro) ro.unobserve(ref.current);
    (ref as { current: HTMLDivElement | null }).current = el;
    if (el && ro) ro.observe(el);
  };
  return [setRef, w] as const;
}

function ticks(lo: number, hi: number, n = 5): number[] {
  const span = hi - lo || 1;
  const raw = span / n;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= n + 1) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(10));
  return out;
}

function TableView({ headers, rows, label }: { headers: string[]; rows: (string | number)[][]; label: string }) {
  return (
    <details className="table-view">
      <summary>Show the numbers ({label})</summary>
      <div className="table-scroll">
        <table className="data-table">
          <thead><tr>{headers.map((h) => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className={typeof c === "number" ? "mono num" : undefined}>{typeof c === "number" ? fmt(c, 3) : c}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </details>
  );
}

/* ------------------------------------------------------------------ dot and whisker with a "hard to detect" zone */
export type DotRow = { id: string; label: string; est: number; lo: number; hi: number; zone?: number; good?: boolean; note?: string };

export function DotWhisker({ rows, caption, unit, zoneLabel, estLabel = "Estimate", intervalLabel = "95% interval", truth }: {
  rows: DotRow[]; caption: string; unit: string; zoneLabel?: string; estLabel?: string; intervalLabel?: string; truth?: number;
}) {
  const [ref, w] = useWidth();
  const [hover, setHover] = useState<string | null>(null);
  const narrow = w < 560;
  const labW = narrow ? 0 : 190;
  const rowH = narrow ? (rows.length > 12 ? 34 : 44) : rows.length > 12 ? 20 : 30;
  const M = { l: labW + 12, r: 16, t: 14, b: 34 };
  const H = M.t + M.b + rows.length * rowH;
  const lo = Math.min(0, ...rows.map((r) => Math.min(r.lo, -(r.zone ?? 0))), truth ?? 0);
  const hi = Math.max(0, ...rows.map((r) => Math.max(r.hi, r.zone ?? 0)), truth ?? 0);
  const pad = (hi - lo) * 0.06;
  const x = (v: number) => M.l + ((v - (lo - pad)) / (hi - lo + 2 * pad)) * (w - M.l - M.r);
  const tk = ticks(lo - pad, hi + pad, narrow ? 4 : 6);
  const h = rows.find((r) => r.id === hover);
  return (
    <figure className="chart" ref={ref}>
      <div className="legend">
        <span><i className="key-dot" style={{ background: INK }} />{estLabel}</span>
        <span><i className="key-line" style={{ background: C1 }} />{intervalLabel}</span>
        {zoneLabel && <span><i className="key-band" style={{ background: ZONE }} />{zoneLabel}</span>}
      </div>
      <div className="chart-area">
        <svg width={w} height={H} role="group" aria-label={caption}>
          {tk.map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={M.t} y2={H - M.b} stroke={t === 0 ? INK2 : GRID} strokeWidth={t === 0 ? 1.5 : 1} />
              <text x={x(t)} y={H - M.b + 16} textAnchor="middle" fontSize="12" fill={INK2}>{fmt(t, Math.abs(t) < 1 && t !== 0 ? 2 : 1)}</text>
            </g>
          ))}
          {truth != null && <line x1={x(truth)} x2={x(truth)} y1={M.t} y2={H - M.b} stroke={C3} strokeWidth={2} strokeDasharray="5 4" />}
          <text x={(M.l + w - M.r) / 2} y={H - 4} textAnchor="middle" fontSize="12" fill={INK2}>{unit}</text>
          {rows.map((r, i) => {
            const cy = M.t + i * rowH + rowH / 2 + (narrow ? 7 : 0);
            const on = hover === r.id;
            return (
              <g key={r.id} tabIndex={0} aria-label={`${r.label}: ${estLabel.toLowerCase()} ${fmt(r.est, 3)}, interval ${fmt(r.lo, 3)} to ${fmt(r.hi, 3)}`}
                 onPointerEnter={() => setHover(r.id)} onPointerLeave={() => setHover(null)} onFocus={() => setHover(r.id)} onBlur={() => setHover(null)}>
                <rect x={M.l} y={cy - rowH / 2} width={w - M.l - M.r} height={rowH} fill={on ? "#FBF2DA" : "transparent"} />
                {r.zone != null && <rect x={x(-r.zone)} y={cy - 7} width={x(r.zone) - x(-r.zone)} height={14} fill={ZONE} rx={3} />}
                <line x1={x(r.lo)} x2={x(r.hi)} y1={cy} y2={cy} stroke={r.good === false ? C2 : C1} strokeWidth={3} strokeLinecap="round" />
                <circle cx={x(r.est)} cy={cy} r={5} fill={INK} stroke="#fff" strokeWidth={2} />
                {narrow
                  ? <text x={M.l} y={cy - 12} fontSize="12" fill={INK}>{r.label}</text>
                  : <text x={labW} y={cy + 4} textAnchor="end" fontSize="13" fill={INK}>{r.label}</text>}
              </g>
            );
          })}
        </svg>
        {h && (
          <div className="tip uc-tip" role="status">
            <strong>{h.label}</strong><br />
            {estLabel}: <span className="mono">{fmt(h.est, 3)}</span><br />
            {intervalLabel}: <span className="mono">{fmt(h.lo, 3)} to {fmt(h.hi, 3)}</span>
            {h.zone != null && <><br />{zoneLabel}: <span className="mono">±{fmt(h.zone, 3)}</span></>}
            {h.note && <><br />{h.note}</>}
          </div>
        )}
      </div>
      <figcaption>{caption}</figcaption>
      <TableView label={caption} headers={["Row", estLabel, "Low", "High", ...(rows.some((r) => r.zone != null) ? [zoneLabel ?? "Zone"] : [])]}
                 rows={rows.map((r) => [r.label, r.est, r.lo, r.hi, ...(r.zone != null ? [r.zone] : [])])} />
    </figure>
  );
}

/* ------------------------------------------------------------------ line chart with crosshair */
export type LineSeries = { key: string; label: string; short?: string; color: string; dash?: string; points: { x: number; y: number | null }[] };

/* A path that breaks at missing values (y = null) instead of drawing across gaps. */
function pathOf(points: { x: number; y: number | null }[], X: (v: number) => number, Y: (v: number) => number) {
  let d = "", pen = false;
  for (const p of points) {
    if (p.y == null || Number.isNaN(p.y)) { pen = false; continue; }
    d += `${pen ? "L" : "M"}${X(p.x).toFixed(1)},${Y(p.y).toFixed(1)}`;
    pen = true;
  }
  return d;
}

export function LineChart({ series, caption, xTitle, yTitle, yMax, yMin = 0, refY, refX, xFmt = (v: number) => fmt(v, 2), yFmt = (v: number) => `${Math.round(100 * v)}%`, height = 300, logY = false }: {
  series: LineSeries[]; caption: string; xTitle: string; yTitle: string; yMax?: number; yMin?: number; refY?: { y: number; label: string }; refX?: { x: number; label: string };
  xFmt?: (v: number) => string; yFmt?: (v: number) => string; height?: number; logY?: boolean;
}) {
  const [ref, w] = useWidth();
  const [hx, setHx] = useState<number | null>(null);
  const M = { l: 52, r: w < 560 ? 16 : 120, t: 14, b: 44 };
  const all = series.flatMap((s) => s.points).filter((p) => p.y != null) as { x: number; y: number }[];
  const x0 = Math.min(...all.map((p) => p.x)), x1 = Math.max(...all.map((p) => p.x));
  const y1 = yMax ?? Math.max(...all.map((p) => p.y)) * 1.04;
  const X = (v: number) => M.l + ((v - x0) / (x1 - x0 || 1)) * (w - M.l - M.r);
  const lo = logY ? Math.max(1e-9, Math.min(...all.map((p) => p.y)) * 0.92) : yMin;
  const hiY = logY ? Math.max(...all.map((p) => p.y)) * 1.08 : y1;
  const Y = (v: number) => logY
    ? height - M.b - ((Math.log(Math.max(v, 1e-9)) - Math.log(lo)) / (Math.log(hiY) - Math.log(lo) || 1)) * (height - M.t - M.b)
    : height - M.b - ((v - lo) / ((y1 - lo) || 1)) * (height - M.t - M.b);
  const yTicks = logY
    ? [1, 2, 5].flatMap((m) => [-2, -1, 0, 1, 2, 3, 4].map((e) => m * 10 ** e)).filter((t) => t >= lo && t <= hiY).sort((a, b) => a - b)
    : ticks(lo, y1, 4);
  const xs = Array.from(new Set(series.flatMap((s) => s.points.map((p) => p.x)))).sort((a, b) => a - b);
  const lastY = (s: LineSeries) => { for (let i = s.points.length - 1; i >= 0; i--) if (s.points[i].y != null) return s.points[i].y as number; return 0; };
  const valAt = (s: LineSeries, x: number) => s.points.find((q) => q.x === x)?.y ?? null;
  const ends = series.map((s) => Y(lastY(s))).sort((a, b) => a - b);
  const endLabelOk = ends.every((v, i) => i === 0 || v - ends[i - 1] > 14);   // direct labels only where they do not collide
  const near = hx == null ? null : xs.reduce((a, b) => (Math.abs(b - hx) < Math.abs(a - hx) ? b : a), xs[0]);
  const onMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    setHx(x0 + ((e.clientX - r.left - M.l) / (w - M.l - M.r)) * (x1 - x0));
  };
  const onKey = (e: React.KeyboardEvent) => {
    if (!["ArrowLeft", "ArrowRight"].includes(e.key)) return;
    e.preventDefault();
    const i = near == null ? 0 : xs.indexOf(near) + (e.key === "ArrowRight" ? 1 : -1);
    setHx(xs[Math.max(0, Math.min(xs.length - 1, i))]);
  };
  return (
    <figure className="chart" ref={ref}>
      {series.length > 1 && (
        <div className="legend">{series.map((s) => <span key={s.key}><i className="key-line" style={{ background: s.color }} />{s.label}</span>)}</div>
      )}
      <div className="chart-area">
        <svg width={w} height={height} role="group" aria-label={caption} tabIndex={0} onPointerMove={onMove} onPointerLeave={() => setHx(null)}
             onKeyDown={onKey} onFocus={() => hx == null && setHx(xs[Math.floor(xs.length / 2)])} onBlur={() => setHx(null)}>
          {yTicks.map((t) => (
            <g key={t}><line x1={M.l} x2={w - M.r} y1={Y(t)} y2={Y(t)} stroke={GRID} /><text x={M.l - 6} y={Y(t) + 4} textAnchor="end" fontSize="12" fill={INK2}>{yFmt(t)}</text></g>
          ))}
          {ticks(x0, x1, w < 560 ? 4 : 6).map((t) => (
            <text key={t} x={X(t)} y={height - M.b + 16} textAnchor="middle" fontSize="12" fill={INK2}>{xFmt(t)}</text>
          ))}
          <text x={(M.l + w - M.r) / 2} y={height - 6} textAnchor="middle" fontSize="12" fill={INK2}>{xTitle}</text>
          <text x={12} y={M.t + 2} fontSize="12" fill={INK2} transform={`rotate(-90 12 ${M.t + 2})`} textAnchor="end">{yTitle}</text>
          {refY && <g><line x1={M.l} x2={w - M.r} y1={Y(refY.y)} y2={Y(refY.y)} stroke={INK2} strokeDasharray="4 4" /><text x={M.l + 4} y={Y(refY.y) - 5} fontSize="12" fill={INK2}>{refY.label}</text></g>}
          {refX && refX.x >= x0 && refX.x <= x1 && <g><line x1={X(refX.x)} x2={X(refX.x)} y1={M.t} y2={height - M.b} stroke={C3} strokeWidth={2} strokeDasharray="5 4" /><text x={X(refX.x) + 4} y={M.t + 12} fontSize="12" fill={INK}>{refX.label}</text></g>}
          {series.map((s) => (
            <g key={s.key}>
              <path d={pathOf(s.points, X, Y)} fill="none" stroke={s.color} strokeWidth={series.length > 3 ? 2 : 2.5} strokeDasharray={s.dash} />
              {w >= 560 && endLabelOk && <text x={w - M.r + 6} y={Y(lastY(s)) + 4} fontSize="12" fill={INK}>{s.short ?? s.label}</text>}
            </g>
          ))}
          {near != null && (
            <g>
              <line x1={X(near)} x2={X(near)} y1={M.t} y2={height - M.b} stroke={INK2} />
              {series.map((s) => { const v = valAt(s, near); return v == null ? null : <circle key={s.key} cx={X(near)} cy={Y(v)} r={4.5} fill={s.color} stroke="#fff" strokeWidth={2} />; })}
            </g>
          )}
        </svg>
        {near != null && (
          <div className="tip uc-tip" role="status">
            <strong>{xTitle}: <span className="mono">{xFmt(near)}</span></strong>
            {series.map((s) => { const v = valAt(s, near); return <div key={s.key}><i className="key-line" style={{ background: s.color }} /> {s.label}: <span className="mono">{v == null ? "n/a" : yFmt(v)}</span></div>; })}
          </div>
        )}
      </div>
      <figcaption>{caption}</figcaption>
      <TableView label={caption} headers={[xTitle, ...series.map((s) => s.label)]}
                 rows={xs.filter((_, i) => i % Math.ceil(xs.length / 15) === 0).map((v) => [xFmt(v), ...series.map((s) => { const y = valAt(s, v); return y == null ? "n/a" : yFmt(y); })])} />
    </figure>
  );
}

/* ------------------------------------------------------------------ horizontal bars, one series, direct value labels */
export function HBars({ rows, caption, max = 1, valueFmt = (v: number) => `${Math.round(100 * v)}%`, color = C1 }: {
  rows: { label: string; value: number; note?: string }[]; caption: string; max?: number; valueFmt?: (v: number) => string; color?: string;
}) {
  const [ref, w] = useWidth();
  const narrow = w < 560;
  const labW = narrow ? 0 : 270, rowH = narrow ? 42 : 28;
  const M = { l: labW + 10, r: 56, t: 6, b: 6 };
  const H = M.t + M.b + rows.length * rowH;
  const X = (v: number) => (v / max) * (w - M.l - M.r);
  return (
    <figure className="chart" ref={ref}>
      <div className="chart-area">
        <svg width={w} height={H} role="group" aria-label={caption}>
          {rows.map((r, i) => {
            const y = M.t + i * rowH + (narrow ? 18 : 4);
            return (
              <g key={r.label}>
                {narrow ? <text x={M.l} y={y - 5} fontSize="12" fill={INK}>{r.label}</text>
                        : <text x={labW} y={y + 14} textAnchor="end" fontSize="13" fill={INK}>{r.label}</text>}
                <rect x={M.l} y={y} width={Math.max(2, X(r.value))} height={18} rx={4} fill={color} />
                <text x={M.l + X(r.value) + 6} y={y + 14} fontSize="12" fill={INK} className="mono">{valueFmt(r.value)}</text>
              </g>
            );
          })}
        </svg>
      </div>
      <figcaption>{caption}</figcaption>
    </figure>
  );
}

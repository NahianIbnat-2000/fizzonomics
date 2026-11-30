import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { DivergingBars, fmt } from "../components/Charts";
import { Dataset, PAPER, repoFile, useSiteJson } from "../data";

function StatusNote({ children }: { children: React.ReactNode }) {
  return (
    <aside className="status-note" role="note">
      <span className="tag bottled">Freshly Bottled</span>
      <div>{children}</div>
    </aside>
  );
}

const FIRMS = [
  ["Coca-Cola", "KO", "Brand owner"],
  ["PepsiCo", "PEP", "Diversified food and beverage (company-wide figures)"],
  ["Keurig Dr Pepper", "KDP", "Diversified beverage (three reporting periods)"],
  ["Monster Beverage", "MNST", "Energy drinks"],
  ["Celsius Holdings", "CELH", "Energy drinks"],
  ["Coca-Cola Consolidated", "COKE", "Bottler"],
  ["National Beverage", "FIZZ", "Other non-alcoholic"],
  ["Vita Coco", "COCO", "Other non-alcoholic (from its 2021 listing)"],
];

type FirmJson = {
  primary: { driver: string; label: string; Lambda: number; se_cr1: number; se_dk: number; p_wcr: number; p_perm: number; n: number; units: number; loo_min: number; loo_max: number }[];
  margin_change: { unit: string; class: string; gm_2019: number; gm_2022_25: number; change_pp: number }[];
  exposure: { unit: string; cost_share: number; class: string }[];
};
const UNIT_NAME: Record<string, string> = {
  KO: "Coca-Cola", PEP: "PepsiCo", KDP: "Keurig Dr Pepper", KDP_DPS: "Dr Pepper Snapple", MNST: "Monster",
  CELH: "Celsius", COKE: "Coca-Cola Consolidated", FIZZ: "National Beverage", COCO: "Vita Coco",
};

function FirmResults() {
  const s = useSiteJson<FirmJson>("results/firm.json");
  if (s.status !== "ready" || !s.data.primary) return null;
  const d = s.data;
  const maxP = Math.min(...d.primary.map((r) => r.p_wcr));
  const rows = [...d.margin_change].sort((a, b) => b.change_pp - a.change_pp).map((r) => ({
    key: r.unit, label: UNIT_NAME[r.unit] ?? r.unit, sub: r.class, value: r.change_pp,
    detail: `${r.gm_2019.toFixed(1)}% in 2019, ${r.gm_2022_25.toFixed(1)}% in 2022 to 2025`,
  }));
  return (
    <>
      <h2>Results</h2>
      <ul className="findings">
        <li>
          <span className="tag">Null result</span>
          <h3>Margins of cost-heavy firms don't react more to commodity prices</h3>
          <p>Firms that spend more of their revenue on ingredients and packaging should see their margins squeezed more when
            commodities get expensive. We find no sign of it: the smallest p-value is <span className="mono">{maxP.toFixed(2)}</span>.</p>
        </li>
        <li>
          <span className="tag">Exploratory</span>
          <h3>No broad margin boom after 2020</h3>
          <p>Soft drink prices rose faster than general inflation after 2020, but most companies' gross margins were flat or lower
            in 2022 to 2025 than in 2019. Prices seem to have kept pace with costs rather than widened margins.</p>
        </li>
      </ul>

      <h3>Gross margin change, 2019 to 2022–2025</h3>
      <p className="small">Percentage points. Company-wide figures, including non-soda products and sales outside the US. Exploratory: not part of the pre-registered plan.</p>
      <DivergingBars rows={rows} unit="percentage points" caption="Change in gross margin from 2019 to 2022 to 2025, by company"
                     tableHeaders={["Company", "Change (pp)", "Margins"]} />

      <h3>Pre-registered test</h3>
      <p className="small">
        Extra change in gross margin (percentage points) after a 1% commodity price rise, summed over five quarters, for a firm whose
        cost share was 10 points higher before the sample. Only relative effects: anything that hits all firms alike is removed.
      </p>
      <div className="table-scroll">
        <table className="data-table">
          <thead><tr><th>Commodity</th><th>Estimate (SE)</th><th>p-value (wild bootstrap)</th><th>p-value (permutation)</th><th>Range leaving one firm out</th></tr></thead>
          <tbody>
            {d.primary.map((r) => (
              <tr key={r.driver}>
                <td>{r.label}</td>
                <td className="mono num">{fmt(r.Lambda, 3)} ({r.se_cr1.toFixed(3)})</td>
                <td className="mono num">{r.p_wcr.toFixed(3)}</td>
                <td className="mono num">{r.p_perm.toFixed(3)}</td>
                <td className="mono num">{fmt(r.loo_min, 2)} to {fmt(r.loo_max, 2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="small">
        {d.primary[0].units} reporting units, {d.primary[0].n} firm-quarters. With this few firms, standard errors are unreliable, so the
        p-values come from a wild cluster bootstrap and from shuffling the cost shares across firms. Details in
        the <a href={repoFile("docs/deviations.md")}>deviations log</a> and the <a href={repoFile("research/outputs/firm/RESULTS_FIRM.md")}>full results</a>.
      </p>
    </>
  );
}

export function MarketTerminal() {
  return (
    <div className="wrap page analytical">
      <p className="eyebrow">Company fundamentals</p>
      <h1>Market Terminal</h1>
      <p className="lede">Gross margins from SEC filings, by company and business model, and how they respond to commodity prices.</p>
      <StatusNote>
        Stock prices, returns and valuation multiples are left out until we have a data source whose licence allows it.
      </StatusNote>
      <FirmResults />
      <h2>Companies in the panel</h2>
      <table className="data-table">
        <thead><tr><th>Company</th><th>Ticker</th><th>Classification (an analytical choice)</th></tr></thead>
        <tbody>{FIRMS.map(([n, t, c]) => <tr key={t}><td>{n}</td><td className="mono">{t}</td><td>{c}</td></tr>)}</tbody>
      </table>
      <p className="small">Coca-Cola Europacific Partners and Coca-Cola HBC report annually under IFRS and join as an annual layer later.
        Keurig Dr Pepper counts as separate units before and after its 2018 merger; the post-2026 JDE Peet's unit is too new to estimate.</p>
      <p className="small"><strong>Survivorship:</strong> the panel holds only companies that still file with the SEC today. Bottlers and brands that were
        acquired, merged or delisted earlier are missing, so the margins describe survivors and may not represent the whole industry.</p>
    </div>
  );
}

const HYP: [string, string, string][] = [
  ["Corn syrup, aluminium and energy price rises are followed by higher soft drink producer prices.", "Not supported",
   "Oil showed a pattern in the full sample, but it comes from the 2020s price surge."],
  ["Prices respond differently to cost rises than to cost falls.", "Not supported", "Same oil caveat."],
  ["Producer price changes pass through to consumer prices.", "Not supported", "Positive but imprecise; may have weakened over time."],
  ["Companies with different business models show different margin responses (relative effects only).", "Not supported",
   "Tested with pre-sample cost shares; no difference detected."],
];

export function Research() {
  const meta = useSiteJson<{ release: string; paper: { version: string; title: string } }>("results/release.json");
  const links: [string, string, string][] = [
    ["LaTeX source of the report", "research/paper/main.tex", "Text, tables and figures are generated by research/paper/make_assets.py"],
    ["Analysis plan (pre-registered, tag prereg-v1)", "docs/analysis-plan.md", "Hypotheses, models, tests, robustness checks"],
    ["Deviations log", "docs/deviations.md", "Every change to the plan, with date and reason"],
    ["Dataset registry", "data/metadata/registry.yaml", "Identifiers, units, licences, status"],
    ["Data audit report", "data/metadata/audit/AUDIT_REPORT.md", "Downloaded counts, gaps, company eligibility"],
    ["Build report", "data/gold/BUILD_REPORT.md", "What the latest data build produced"],
  ];
  return (
    <div className="wrap page analytical">
      <p className="eyebrow">Research Hub</p>
      <h1>What's Inside?</h1>
      <p className="lede">
        {meta.status === "ready" ? <>Research report <em>{meta.data.paper.title}</em>, version {meta.data.paper.version}.</> : "Research report."} Not peer-reviewed.
      </p>
      {meta.status === "ready" && <p className="small">Platform release {meta.data.release}. The report keeps its own version: a release can change the website without changing the report.</p>}
      <div className="btns">
        <a className="btn primary" href={PAPER} target="_blank" rel="noopener">Read the report (PDF)</a>
        <a className="btn secondary" href={PAPER} download>Download PDF</a>
      </div>
      <p className="small">Research report, December 2026, 26 pages: literature review, data, methods, results and limitations.</p>
      <h2>Transparency</h2>
      <ul className="link-list">
        {links.map(([t, p, d]) => <li key={p}><a href={repoFile(p)}>{t}</a><span className="muted"> {d}</span></li>)}
      </ul>
      <h2>Hypotheses</h2>
      <ol className="hyp">
        {HYP.map(([text, status, note]) => (
          <li key={text}>
            <span className={`tag ${status === "Not supported" ? "deferred" : status === "Untested" ? "bottled" : "progress"}`}>{status}</span>{" "}
            {text} <span className="small">{note}</span>
          </li>
        ))}
      </ol>
      <p className="small">
        "Not supported" means the pre-registered test did not survive the correction for multiple tests. The estimates and
        charts are in the <Link to="/commodity-lab">Commodity Lab</Link> and the <Link to="/market-terminal">Market Terminal</Link>.
      </p>
    </div>
  );
}

const SOURCE_LINK: Record<string, string> = {
  BLS: "https://www.bls.gov/data/",
  "World Bank Pink Sheet": "https://www.worldbank.org/en/research/commodity-markets",
  "USDA ERS": "https://www.ers.usda.gov/data-products/sugar-and-sweeteners-yearbook-tables",
};

export function DataExplorer() {
  const s = useSiteJson<Dataset[]>("datasets.json");
  const [q, setQ] = useState("");
  const [src, setSrc] = useState("All");
  const rows = useMemo(() => {
    if (s.status !== "ready") return [];
    return s.data.filter((d) => (src === "All" || d.source === src) && (d.id + " " + (d.units ?? "")).toLowerCase().includes(q.toLowerCase()));
  }, [s, q, src]);
  return (
    <div className="wrap page analytical">
      <p className="eyebrow">Crack Open the Data</p>
      <h1>Data Explorer</h1>
      <p className="lede">Every dataset in the pipeline: where it comes from, what it covers, and what is missing.</p>
      {s.status === "loading" && <p className="muted">Brewing the numbers…</p>}
      {s.status === "missing" && <p className="empty">The dataset list appears after the first data build.</p>}
      {s.status === "ready" && (
        <>
          <div className="filters">
            <label>Search <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. WPU0262 or hfcs" /></label>
            <label>Source{" "}
              <select value={src} onChange={(e) => setSrc(e.target.value)}>
                {["All", ...Object.keys(SOURCE_LINK)].map((o) => <option key={o}>{o}</option>)}
              </select>
            </label>
            <span className="muted" aria-live="polite">{rows.length} of {s.data.length} datasets</span>
          </div>
          <div className="table-scroll">
            <table className="data-table">
              <thead><tr><th>Series</th><th>Source</th><th>Units</th><th>Observations</th><th>Coverage</th><th>Missing months</th><th>Licence</th></tr></thead>
              <tbody>
                {rows.map((d) => (
                  <tr key={d.id}>
                    <td className="mono">{d.id}</td>
                    <td><a href={SOURCE_LINK[d.source]}>{d.source}</a></td>
                    <td>{d.units ?? "n/a"}</td>
                    <td className="mono num">{d.n_obs.toLocaleString()}</td>
                    <td className="mono">{d.first} to {d.last}</td>
                    <td className="mono num">{d.n_missing}</td>
                    <td className="small">{d.licence}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="small">Missing months are listed in the <a href={repoFile("data/metadata/audit/gaps.csv")}>gap file</a> and are never filled in.</p>
        </>
      )}
    </div>
  );
}

export function About() {
  return (
    <div className="wrap page">
      <p className="eyebrow">About</p>
      <h1>Serious research, extra carbonation</h1>
      <p className="lede">
        Fizzonomics is an independent research project by Nahian Ibnat on the economics of the soft drink industry: commodity
        costs, prices, margins and policy.
      </p>
      <p>
        It uses free, public data: the US Bureau of Labor Statistics, the World Bank, the USDA Economic Research Service
        and SEC filings. Code and data rules are open on <a href="https://github.com/NahianIbnat-2000/fizzonomics">GitHub</a>.
      </p>
      <p className="small">Fizzonomics is not affiliated with, or endorsed by, any beverage company. All illustrations are original.</p>
    </div>
  );
}

const ROADMAP: [string, string, string][] = [
  ["Cola Wars", "Future", "Segment data from filings; pricing-power proxies clearly labelled. No market-share index (HHI): it needs paid data."],
  ["The Next Sip (forecasting)", "Future", "Firm panel built with filing dates, so forecasts only use what was public at the time."],
  ["Sugar Tax Atlas", "Future", "World Bank sugar-tax database (licence confirmed). Descriptive only."],
  ["The Anatomy of a Soda", "Future", "Every cost share sourced or labelled hypothetical."],
  ["Behind the Label", "Future", "Short explainers, each linked to a dataset in the Data Explorer."],
  ["Macro Lab", "Blocked", "Needs stock price data with a licence that allows it."],
  ["The Bubble Index", "Blocked", "Needs licensed stock and total-return data."],
  ["Fizz Map", "Deferred", "Needs trade data with clear redistribution rights."],
  ["Shrinkflation Lab", "Deferred", "Needs legal, free product-level size and price history."],
];

export function Labs() {
  return (
    <div className="wrap page">
      <p className="eyebrow">Labs</p>
      <h1>Freshly Bottled</h1>
      <p className="lede">Modules on the way, and what each one needs before it can launch.</p>
      <ul className="roadmap">
        {ROADMAP.map(([n, st, need]) => (
          <li key={n}>
            <span className={`tag ${st.toLowerCase()}`}>{st}</span>
            <h2>{n}</h2>
            <p>{need}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function NotFound() {
  return (
    <div className="wrap page">
      <h1>Well, That Went Flat.</h1>
      <p className="lede">This page doesn't exist.</p>
      <Link className="btn primary" to="/">Back to the homepage</Link>
    </div>
  );
}

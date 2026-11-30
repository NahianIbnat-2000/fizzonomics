import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Dataset, repoFile, useSiteJson } from "../data";

function StatusNote({ children }: { children: React.ReactNode }) {
  return (
    <aside className="status-note" role="note">
      <span className="tag bottled">Freshly Bottled</span>
      <div>{children}</div>
    </aside>
  );
}

export function CommodityLab() {
  return (
    <div className="wrap page analytical">
      <p className="eyebrow">Flagship study</p>
      <h1>The Price of a Bubble</h1>
      <p className="lede">
        How do corn syrup, aluminium and energy prices move through to the prices US soft drink makers charge, and then
        to what shoppers pay? And do prices rise faster than they fall?
      </p>
      <StatusNote>
        No results yet. The analysis plan was fixed and tagged before any estimation. Estimates appear here only once
        they come out of the research pipeline.
      </StatusNote>
      <h2>The chain we measure</h2>
      <table className="data-table">
        <thead><tr><th>Stage</th><th>Outcome</th><th>Driven by</th><th>Primary sample</th></tr></thead>
        <tbody>
          <tr><td>1</td><td>Producer price index, soft drinks (BLS WPU0262)</td><td>Corn syrup (HFCS-42), aluminium, crude oil</td><td>1994 onward</td></tr>
          <tr><td>2</td><td>Consumer price index, carbonated drinks (BLS CUUR0000SEFN01)</td><td>Producer price index, soft drinks</td><td>1978 onward</td></tr>
        </tbody>
      </table>
      <p className="small">
        Methods: local projections with separate effects for price rises and falls, cross-checked with a nonlinear ARDL.
        Read the <a href={repoFile("docs/analysis-plan.md")}>analysis plan</a> and the{" "}
        <a href={repoFile("docs/deviations.md")}>log of changes to it</a>.
      </p>
      <p className="small">
        Global commodity prices are not the prices individual companies pay: firms hedge, sign long contracts and buy
        locally. Results will be described as responses to observed price changes, not as causal shocks.
      </p>
    </div>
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

export function MarketTerminal() {
  return (
    <div className="wrap page analytical">
      <p className="eyebrow">Company fundamentals</p>
      <h1>Market Terminal</h1>
      <p className="lede">Revenue, gross margin and operating margin from SEC filings, by company and business model.</p>
      <StatusNote>
        Charts arrive with the first data release. Stock prices, returns and valuation multiples are left out until we
        have a data source whose licence allows it.
      </StatusNote>
      <h2>Companies in the panel</h2>
      <table className="data-table">
        <thead><tr><th>Company</th><th>Ticker</th><th>Classification (an analytical choice)</th></tr></thead>
        <tbody>{FIRMS.map(([n, t, c]) => <tr key={t}><td>{n}</td><td className="mono">{t}</td><td>{c}</td></tr>)}</tbody>
      </table>
      <p className="small">Coca-Cola Europacific Partners and Coca-Cola HBC report annually under IFRS and join as an annual layer later.</p>
    </div>
  );
}

export function FizzFactory() {
  return (
    <div className="wrap page">
      <p className="eyebrow">Interactive simulator</p>
      <h1>The Fizz Factory</h1>
      <p className="lede">What happens to a drink's cost, price and margin when ingredients get expensive?</p>
      <StatusNote>
        Being built. You will set corn syrup, aluminium, energy and packaging costs, pass-through and demand
        assumptions, and see every formula. All outputs will be labelled as hypothetical, separate from estimated results.
      </StatusNote>
    </div>
  );
}

export function Research() {
  const links: [string, string, string][] = [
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
        Working paper in progress: <em>From Sugar to Shareholders: Commodity Price Transmission, Asymmetric Pricing and
        Corporate Performance in the US Soft Drink Industry</em>. Not peer-reviewed.
      </p>
      <h2>Transparency</h2>
      <ul className="link-list">
        {links.map(([t, p, d]) => <li key={p}><a href={repoFile(p)}>{t}</a><span className="muted"> {d}</span></li>)}
      </ul>
      <h2>Hypotheses</h2>
      <ol className="hyp">
        <li>Corn syrup, aluminium and energy price rises are followed by higher soft drink producer prices.</li>
        <li>Prices respond differently to cost rises than to cost falls.</li>
        <li>Producer price changes pass through to consumer prices.</li>
        <li>Companies with different business models show different margin responses (relative effects only).</li>
      </ol>
      <p className="small">All hypotheses are untested. Failed and inconclusive results will be published here too.</p>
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

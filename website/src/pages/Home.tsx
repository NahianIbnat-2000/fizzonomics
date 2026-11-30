import { useState } from "react";
import { Link } from "react-router-dom";
import { PAPER, SiteStats, useSiteJson } from "../data";
import { Label } from "../components/Label";
import type { EvidenceJson } from "./Evidence";

const base = import.meta.env.BASE_URL;

const STAGES = [
  { id: "inputs", label: "Inputs", lab: "Commodity Lab", to: "/commodity-lab",
    text: "Corn syrup, aluminium and energy are bought on commodity markets. Their prices are the starting point of the chain we measure." },
  { id: "production", label: "Production", lab: "Commodity Lab", to: "/commodity-lab",
    text: "Bottlers turn syrup, water and gas into drinks. Their selling prices show up in the producer price index for soft drinks." },
  { id: "packaging", label: "Packaging", lab: "Commodity Lab", to: "/commodity-lab",
    text: "Cans and bottles are a large cost. We track aluminium prices and the price index for aluminium cans." },
  { id: "distribution", label: "Distribution", lab: "Freshly Bottled", to: "/labs",
    text: "Trucks, warehouses and fuel move drinks to stores. Freight costs are on our roadmap, not yet in the data." },
  { id: "shelf", label: "Shelf price", lab: "Commodity Lab", to: "/commodity-lab",
    text: "What shoppers pay: the consumer price index for carbonated drinks, monthly since 1978." },
  { id: "profits", label: "Profits", lab: "Market Terminal", to: "/market-terminal",
    text: "Revenue and cost of goods from company filings show how margins move when costs change." },
  { id: "returns", label: "Returns", lab: "Freshly Bottled", to: "/labs",
    text: "Shareholder returns need licensed stock price data. Until we have it, this stage stays on the roadmap." },
];

const CARDS = [
  { title: "The Price of a Bubble", to: "/commodity-lab", status: "Results in" },
  { title: "When Sugar Gets Expensive", to: "/fizz-factory", status: "Try the simulator" },
  { title: "The Economics of the Cola Wars", to: "/labs", status: "Freshly Bottled" },
  { title: "From Factory to Shareholder", to: "/market-terminal", status: "Results in" },
  { title: "Are Soft Drinks Recession-Proof?", to: "/labs", status: "Freshly Bottled" },
  { title: "What Happens When Governments Tax Sugar?", to: "/labs", status: "Freshly Bottled" },
];

function Stats() {
  const s = useSiteJson<SiteStats>("site-stats.json");
  if (s.status === "loading") return <p className="muted">Brewing the numbers…</p>;
  if (s.status === "missing")
    return <p className="empty">Project statistics appear here after the first data build. Nothing is shown until it is counted.</p>;
  const d = s.data;
  const items: [string, string][] = [
    ["Price series", d.price_series.toLocaleString()],
    ["Monthly price observations", d.price_observations.toLocaleString()],
    ["Companies in the firm panel", d.companies_in_panel.toLocaleString()],
    ["Firm-quarters", d.firm_quarters.toLocaleString()],
    ["Price coverage", `${d.price_coverage[0]} to ${d.price_coverage[1]}`],
    ["Specifications estimated", d.models_estimated.toLocaleString()],
  ];
  return (
    <>
      <dl className="stats">
        {items.map(([k, v]) => (
          <div key={k} className="stat">
            <dt>{k}</dt>
            <dd className="mono">{v}</dd>
          </div>
        ))}
      </dl>
      <p className="small">
        Counted from the data on {d.built_utc.slice(0, 10)}; latest month in the data: {d.data_as_of.slice(0, 7)}. {d.update_note}
      </p>
    </>
  );
}

export default function Home() {
  const [stage, setStage] = useState(STAGES[0].id);
  const active = STAGES.find((s) => s.id === stage)!;
  return (
    <>
      <section className="hero">
        <div className="wrap hero-grid">
          <div>
            <p className="eyebrow">The beverage economics lab</p>
            <h1 className="visually-hidden">Fizzonomics</h1>
            <img className="hero-wordmark" src={`${base}brand/fizzonomics-wordmark.svg`} alt="" width="640" height="120" />
            <p className="tagline">Measuring the Markets Behind the Bubbles.</p>
            <p className="lede">
              From sugar prices and supermarket shelves to corporate earnings and Wall Street: exploring the economic
              forces behind the soft drink industry.
            </p>
            <div className="btns">
              <Link className="btn primary" to="/data">Crack Open the Data</Link>
              <Link className="btn secondary" to="/research">What's Inside the Research</Link>
              <a className="btn secondary" href={PAPER} target="_blank" rel="noopener">Read the Report (PDF)</a>
            </div>
          </div>
          <div className="hero-art" aria-hidden="true">
            <img src={`${base}brand/can-classic.svg`} alt="" width="200" height="345" />
            <span className="bubble b1" /><span className="bubble b2" /><span className="bubble b3" />
            <span className="bubble b4" /><span className="bubble b5" />
          </div>
        </div>
      </section>

      <section className="wrap section">
        <h2>From sugar to shareholders</h2>
        <p className="muted">Pick a stage to see what it covers and where it lives on the site.</p>
        <div className="journey" role="group" aria-label="Stages of the soft drink price chain">
          {STAGES.map((s, i) => (
            <button key={s.id} className={s.id === stage ? "chip on" : "chip"} aria-pressed={s.id === stage}
                    onClick={() => setStage(s.id)}>
              <span className="mono step">{i + 1}</span> {s.label}
            </button>
          ))}
        </div>
        <div className="journey-panel" aria-live="polite">
          <h3>{active.label}</h3>
          <p>{active.text}</p>
          <Link to={active.to}>Go to {active.lab}</Link>
        </div>
      </section>

      <Inside />

      <section className="wrap section">
        <h2>Research highlights</h2>
        <ul className="cards">
          {CARDS.map((c) => (
            <li key={c.title}>
              <Link className="card" to={c.to}>
                <span className={c.status !== "Freshly Bottled" ? "tag progress" : "tag bottled"}>{c.status}</span>
                <span className="card-title">{c.title}</span>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section className="wrap section">
        <h2>Counted, never typed in</h2>
        <Stats />
      </section>
    </>
  );
}

/* "What's Inside the Research?": the claims flagged home: true in research/claims.yaml, with verdicts computed from outputs. */
function Inside() {
  const ev = useSiteJson<EvidenceJson>("results/evidence.json");
  if (ev.status !== "ready") return null;
  const claims = ev.data.claims.filter((c) => c.home);
  return (
    <section className="wrap section" aria-labelledby="inside-h">
      <h2 id="inside-h">What's Inside the Research?</h2>
      <p className="muted">The main questions, what the data say, and how sure we can be. Each result links to its full evidence.</p>
      <ul className="inside">
        {claims.map((c) => (
          <li key={c.id}>
            <Label k={c.label_key} />
            <h3>{c.question}</h3>
            <p className={`verdict verdict-${c.verdict.key}`}>{c.verdict.text}</p>
            <Link to={`/evidence#claim-${c.id}`}>See the evidence</Link>
          </li>
        ))}
      </ul>
      <p className="small"><Link to="/transparency">What was planned in advance, and what changed</Link></p>
    </section>
  );
}

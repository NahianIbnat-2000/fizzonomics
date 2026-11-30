import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";

const NAV = [
  ["/", "Home"],
  ["/commodity-lab", "Commodity Lab"],
  ["/market-terminal", "Market Terminal"],
  ["/fizz-factory", "Fizz Factory"],
  ["/research", "Research"],
  ["/data", "Data"],
  ["/about", "About"],
  ["/labs", "Labs"],
] as const;

/* The research pages share one main-navigation entry and a second row of tabs, so the main bar stays on one line. */
const RESEARCH = [
  ["/research", "Report and materials"],
  ["/evidence", "Evidence Explorer"],
  ["/uncertainty-lab", "Uncertainty Lab"],
  ["/transparency", "Transparency"],
] as const;
const COMMODITIES = [
  ["/commodity-lab", "Price chain results"],
  ["/ingredients", "Ingredient Intelligence"],
] as const;
const inResearch = (p: string) => RESEARCH.some(([to]) => p === to);
const inCommodities = (p: string) => COMMODITIES.some(([to]) => p === to);

const base = import.meta.env.BASE_URL;

export default function Layout() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => {
    setOpen(false);
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <header className="site-header">
        <div className="wrap header-row">
          <NavLink to="/" className="logo" aria-label="Fizzonomics home">
            <img src={`${base}brand/fizzonomics-wordmark.svg`} alt="Fizzonomics" width="180" height="34" />
          </NavLink>
          <button className="menu-btn" aria-expanded={open} aria-controls="site-nav" onClick={() => setOpen((o) => !o)}>
            {open ? "Close" : "Menu"}
          </button>
          <nav id="site-nav" aria-label="Main" className={open ? "nav open" : "nav"}>
            {NAV.map(([to, label]) => (
              <NavLink key={to} to={to} end={to === "/"}
                       className={({ isActive }) => (isActive || (to === "/research" && inResearch(pathname)) || (to === "/commodity-lab" && inCommodities(pathname)) ? "active" : undefined)}
                       aria-current={(to === "/research" && inResearch(pathname)) || (to === "/commodity-lab" && inCommodities(pathname)) ? "page" : undefined}>
                {label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <img className="crimp" src={`${base}brand/divider-crimp.svg`} alt="" aria-hidden="true" />
      {(inResearch(pathname) || inCommodities(pathname)) && (
        <nav className="subnav wrap" aria-label={inResearch(pathname) ? "Research sections" : "Commodity sections"}>
          {(inResearch(pathname) ? RESEARCH : COMMODITIES).map(([to, label]) => (
            <NavLink key={to} to={to} className={({ isActive }) => (isActive ? "on" : undefined)}>{label}</NavLink>
          ))}
        </nav>
      )}
      <main id="main" tabIndex={-1}>
        <Outlet />
      </main>
      <footer className="site-footer">
        <div className="wrap footer-row">
          <img src={`${base}brand/fizzonomics-mark.svg`} alt="" width="36" height="36" />
          <p className="slogan">Serious Research. Extra Carbonation.</p>
          <p className="small">
            Independent research project by Nahian Ibnat. Not affiliated with any beverage company. Data are updated when
            the pipeline is re-run; nothing here is live.
          </p>
        </div>
      </footer>
    </>
  );
}

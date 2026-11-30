import { useEffect, useState } from "react";

/** Files written by `python -m fizz.build`. They hold counts and coverage only, never results. */
export type SiteStats = {
  built_utc: string;
  data_as_of: string;
  update_note: string;
  price_series: number;
  price_observations: number;
  price_coverage: [string, string];
  companies_in_panel: number;
  firm_quarters: number;
  countries: number;
  models_estimated: number;
};

export type Dataset = {
  id: string;
  source: string;
  units: string | null;
  frequency: string;
  n_obs: number;
  first: string;
  last: string;
  n_missing: number;
  licence: string;
  download_allowed: boolean;
  retrieved_utc: string;
};

type State<T> = { status: "loading" } | { status: "missing" } | { status: "ready"; data: T };

export function useSiteJson<T>(file: string): State<T> {
  const [state, setState] = useState<State<T>>({ status: "loading" });
  useEffect(() => {
    let alive = true;
    fetch(`${import.meta.env.BASE_URL}data/${file}`, { cache: "no-cache" })
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((data: T) => alive && setState({ status: "ready", data }))
      .catch(() => alive && setState({ status: "missing" }));
    return () => {
      alive = false;
    };
  }, [file]);
  return state;
}

export const GITHUB = "https://github.com/NahianIbnat-2000/fizzonomics";
export const repoFile = (path: string) => `${GITHUB}/blob/master/${path}`;

/** The research report, served by the site itself (website/public/papers/). */
export const PAPER = `${import.meta.env.BASE_URL}papers/Ibnat_From_Sugar_to_Shareholders_report.pdf`;

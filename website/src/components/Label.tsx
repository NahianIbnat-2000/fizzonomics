/* Research-status labels used across the site. The wording is fixed so that a reader always sees the same
   distinction between pre-specified, exploratory and hypothetical work. */
export type LabelKey = "prespecified" | "preestimation_amendment" | "exploratory" | "post_estimation" | "descriptive" | "simulation" | "validation" | "post_analysis";

export const LABEL_TEXT: Record<LabelKey, string> = {
  prespecified: "Pre-specified analysis",
  preestimation_amendment: "Pre-estimation amendment",
  exploratory: "Exploratory analysis",
  post_estimation: "Post-estimation robustness investigation",
  descriptive: "Descriptive evidence",
  simulation: "Hypothetical simulation",
  validation: "Simulated validation (not empirical evidence)",
  post_analysis: "Post-estimation analysis",
};

export function Label({ k }: { k: LabelKey }) {
  return <span className={`rlabel rlabel-${k}`}>{LABEL_TEXT[k]}</span>;
}

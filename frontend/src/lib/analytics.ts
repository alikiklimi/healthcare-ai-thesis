import data from '../results/analytics.json'

/**
 * Aggregate analytics for the analytics page (decision #38), generated from committed
 * records by `machine-learning/covid` (`python -m covid_ml.export_app`); a test there
 * keeps it in sync. Reported counts and sample shares only: no rows, nothing user-specific.
 */
export interface WeeklyPoint {
  week: string
  cases: number
}

export interface ForecastRow {
  h: number
  model: string
  n_origins: number
  mae_log: number
  mase: number | null
  diff_vs_naive: number | null
  lo: number | null
  hi: number | null
}

export interface CountrySummary {
  code: string
  country: string
  start: string
  end: string
  weeks: number
  total_cases: number
  total_deaths_reported: number
  deaths_missing_weeks: number
  peak_week: string
  peak_cases: number
  cases_by_year: Record<string, number>
  weekly_cases_approx: WeeklyPoint[]
  forecast: ForecastRow[]
}

export type Band =
  | { band: string; suppressed: true }
  | { band: string; suppressed?: undefined; n: number; share: number; lo: number; hi: number }

export interface AgeBmiDataset {
  id: string
  title: string
  rows: number
  overall_share: number
  by_age: Band[]
  by_bmi: Band[] | null
  min_cell: number
  code: string
}

export interface AnalyticsData {
  status: string
  covid: {
    citation: string
    data_sha256: string
    code: string
    window: string[]
    min_train_weeks: number
    countries: CountrySummary[]
  }
  age_bmi: AgeBmiDataset[]
}

export const analytics = data as AnalyticsData

/** Axis-style compact numbers: 950, 12K, 1.3M. */
export function compact(n: number): string {
  if (n >= 1e6) return `${+(n / 1e6).toFixed(1)}M`
  if (n >= 1e4) return `${Math.round(n / 1e3)}K`
  if (n >= 1e3) return `${+(n / 1e3).toFixed(1)}K`
  return String(n)
}

export function formatDate(iso: string): string {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  })
}

export const pct = (x: number, digits = 1) => `${(100 * x).toFixed(digits)}%`

/** A "nice" axis maximum (1, 2, 2.5 or 5 × 10^k) at or above the data maximum. */
export function niceMax(max: number): number {
  if (max <= 0) return 1
  const p = 10 ** Math.floor(Math.log10(max))
  for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= max) return m * p
  return 10 * p
}

export type Verdict = 'baseline' | 'identical' | 'better' | 'worse' | 'not distinguishable'

/** How a model compares with naive, from the 95% block-bootstrap interval of the MAE difference. */
export function verdict(r: ForecastRow): Verdict {
  if (r.diff_vs_naive === null) return 'baseline'
  if (r.diff_vs_naive === 0 && r.lo === 0 && r.hi === 0) return 'identical'
  if (r.hi !== null && r.hi < 0) return 'better'
  if (r.lo !== null && r.lo > 0) return 'worse'
  return 'not distinguishable'
}

export const FORECAST_MODEL_LABELS: Record<string, string> = {
  naive: 'Naive (last week)',
  drift: 'Drift',
  snaive: 'Seasonal naive (52 weeks)',
  ses: 'Exponential smoothing',
  holt_damped: 'Damped trend',
  lag_ridge: 'Ridge on recent changes',
}

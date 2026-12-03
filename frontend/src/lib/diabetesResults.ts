import data from '../results/diabetesResults.json'

/**
 * D5 diabetes results for the results section. The JSON is generated from committed
 * records by `machine-learning/diabetes` (`python -m diabetes_ml.export_app summary`);
 * a test there keeps it in sync. Aggregates only: no rows and no model parameters.
 */
export interface Interval {
  point: number
  lo: number | null
  hi: number | null
}

export interface ModelResult {
  model: string
  selected: boolean
  pr_auc: Interval | null
  roc_auc: Interval | null
  pr_auc_vs_logreg: Interval | null
}

export interface ThresholdResult {
  policy: string
  recall: Interval | null
  specificity: Interval | null
  precision: Interval | null
}

export interface DatasetResults {
  id: string
  title: string
  role: string
  caveat: string | null
  test_rows: number
  test_prevalence: number
  dummy_pr_auc: number
  selected: string
  models: ModelResult[]
  thresholds: ThresholdResult[]
  top_features: { feature: string; mean_abs_shap: number; direction: number | null }[]
  coding_note: string | null
  model_card: string
  records: { d5: string; d5_code: string; explanations_code: string }
}

export interface DiabetesResultsData {
  status: string
  datasets: DatasetResults[]
}

export const diabetesResults = data as DiabetesResultsData

export const MODEL_LABELS: Record<string, string> = {
  logreg: 'Logistic regression',
  tree: 'Decision tree',
  random_forest: 'Random forest',
  hist_gb: 'Gradient boosting',
  svm: 'Support vector machine',
  mlp: 'Neural network (MLP)',
}

export const POLICY_LABELS: Record<string, string> = {
  default: 'Default rule',
  max_f1: 'Best F1 on development',
  'recall_0.80': 'Recall ≥ 0.80 on development',
}

export function formatInterval(m: Interval | null, signed = false): string {
  if (!m) return '—'
  const f = (x: number) => (signed && x > 0 ? '+' : '') + x.toFixed(3)
  if (m.lo === null || m.hi === null) return f(m.point)
  return `${f(m.point)} [${f(m.lo)}, ${f(m.hi)}]`
}

/** Plain-language direction of a feature's effect on the model score (not a cause). */
export function directionLabel(rho: number | null): string {
  if (rho === null || Math.abs(rho) < 0.3) return 'mixed'
  return rho > 0 ? 'higher value → higher score' : 'higher value → lower score'
}

import type { Bilingual } from '../i18n/core'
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
  title: Bilingual
  role: Bilingual
  caveat: Bilingual | null
  test_rows: number
  test_prevalence: number
  dummy_pr_auc: number
  selected: string
  models: ModelResult[]
  thresholds: ThresholdResult[]
  top_features: { feature: string; mean_abs_shap: number; direction: number | null }[]
  coding_note: Bilingual | null
  model_card: string
  records: { d5: string; d5_code: string; explanations_code: string }
}

export interface DiabetesResultsData {
  status: Bilingual
  datasets: DatasetResults[]
}

export const diabetesResults = data as DiabetesResultsData

/** Direction of a feature's effect on the model score (not a cause), as a dictionary key. */
export function direction(rho: number | null): 'directionMixed' | 'directionUp' | 'directionDown' {
  if (rho === null || Math.abs(rho) < 0.3) return 'directionMixed'
  return rho > 0 ? 'directionUp' : 'directionDown'
}

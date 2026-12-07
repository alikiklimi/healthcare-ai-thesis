export type ModuleStatus = 'planned' | 'in_progress' | 'available' | 'deferred'

export interface ResearchModule {
  id: string
  title: string
  description: string
  status: ModuleStatus
  core: boolean
}

export interface ApiInfo {
  name: string
  version: string
  environment: string
  disclaimer: string
  modules: ResearchModule[]
}

export interface HealthStatus {
  status: 'ok'
  mode: 'research_prototype'
}

/** Pima-format inputs for the Experiment 0 research model (column names match the dataset). */
export interface DiabetesInput {
  Pregnancies: number
  Glucose: number
  BloodPressure: number
  SkinThickness: number
  Insulin: number
  BMI: number
  DiabetesPedigreeFunction: number
  Age: number
}

/** Model output. `positive_class_score` is an uncalibrated model score, not a clinical risk. */
export interface DiabetesPrediction {
  predicted_class: number
  positive_class_score: number
  model_name: string
  model_version: string
  disclaimer: string
}

export type ImageMediaType = 'image/jpeg' | 'image/png'

/** Response of POST /api/v1/dermatology/analyze. While `model.is_placeholder`, there is no class and no score. */
export interface DermatologyAnalysis {
  image: { media_type: ImageMediaType; width: number; height: number }
  model: { name: string; version: string; is_placeholder: boolean }
  predicted_class: string | null
  /** Uncalibrated per-class model scores (HAM10000 `dx` codes); not probabilities of disease. */
  class_scores: { label: string; score: number }[]
  labels: string[]
  message: string
  image_retained: false
  disclaimer: string
}

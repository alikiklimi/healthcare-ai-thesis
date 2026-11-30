export type ModuleStatus = 'planned' | 'in_progress' | 'available'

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

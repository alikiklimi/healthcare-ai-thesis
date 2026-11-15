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

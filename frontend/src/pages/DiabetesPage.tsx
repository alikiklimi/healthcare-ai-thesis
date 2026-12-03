import { DiabetesDemo } from '../components/DiabetesDemo'
import { DiabetesResults } from '../components/DiabetesResults'
import { useI18n } from '../i18n/core'
import { PageHeading } from './PageHeading'

export function DiabetesPage() {
  const { t } = useI18n()
  return (
    <>
      <PageHeading title={t.nav.diabetes} lead={t.pages.diabetesLead} color="green" />
      <DiabetesDemo />
      <DiabetesResults />
    </>
  )
}

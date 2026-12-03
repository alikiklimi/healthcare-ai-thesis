import { AnalyticsPage } from '../components/AnalyticsPage'
import { useI18n } from '../i18n/core'
import { PageHeading } from './PageHeading'

export function AnalyticsRoute() {
  const { t } = useI18n()
  return (
    <>
      <PageHeading title={t.nav.analytics} lead={t.pages.analyticsLead} color="blue" />
      <AnalyticsPage />
    </>
  )
}

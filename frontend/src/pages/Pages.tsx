import { AnalyticsPage } from '../components/AnalyticsPage'
import { DermatologyDemo } from '../components/DermatologyDemo'
import { DiabetesDemo } from '../components/DiabetesDemo'
import { DiabetesResults } from '../components/DiabetesResults'
import { useI18n } from '../i18n/core'
import { href } from '../lib/router'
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

export function DermatologyPage() {
  const { t } = useI18n()
  return (
    <>
      <PageHeading title={t.nav.dermatology} lead={t.pages.dermatologyLead} color="salmon" />
      <DermatologyDemo />
    </>
  )
}

export function AnalyticsRoute() {
  const { t } = useI18n()
  return (
    <>
      <PageHeading title={t.nav.analytics} lead={t.pages.analyticsLead} color="blue" />
      <AnalyticsPage />
    </>
  )
}

export function NotFoundPage() {
  const { t } = useI18n()
  return (
    <>
      <PageHeading title={t.pages.notFoundTitle} lead={t.pages.notFoundBody} />
      <p className="mt-6">
        <a href={href('/')} className="font-medium text-accent underline underline-offset-4">
          {t.pages.notFoundBack}
        </a>
      </p>
    </>
  )
}

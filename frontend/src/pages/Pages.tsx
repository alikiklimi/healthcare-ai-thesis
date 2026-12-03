import { DermatologyDemo } from '../components/DermatologyDemo'
import { useI18n } from '../i18n/core'
import { href } from '../lib/router'
import { PageHeading } from './PageHeading'

export function DermatologyPage() {
  const { t } = useI18n()
  return (
    <>
      <PageHeading title={t.nav.dermatology} lead={t.pages.dermatologyLead} color="salmon" />
      <DermatologyDemo />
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

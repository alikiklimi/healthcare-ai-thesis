import { ModuleGrid } from '../components/ModuleGrid'
import { Notice } from '../components/Notice'
import { TabBox } from '../components/TabBox'
import type { BackendState } from '../hooks/useBackendInfo'
import { useI18n } from '../i18n/core'
import { translateServer } from '../i18n/server'
import { isStaticDemo } from '../lib/api'
import { Reveal } from '../motion/Reveal'
import { Hero } from './home/Hero'
import { HowItWorks } from './home/HowItWorks'
import { KeyNumbers } from './home/KeyNumbers'
import { TopicCards } from './home/TopicCards'

const code = 'rounded bg-sunken px-1.5 py-0.5 font-mono text-xs'

export function HomePage({ backend }: { backend: BackendState }) {
  const { t } = useI18n()
  return (
    <div className="flex flex-col gap-14 sm:gap-20">
      <Reveal>
        <Hero />
      </Reveal>
      <Reveal as="section" aria-label={t.home.statsLabel}>
        <KeyNumbers />
        <Notice className="mt-8" />
      </Reveal>
      <Reveal as="section" id="how-it-works" aria-labelledby="how-it-works-title">
        <HowItWorks />
      </Reveal>
      <Reveal as="section" aria-labelledby="topics-heading">
        <TopicCards />
      </Reveal>
      <Reveal as="section" aria-labelledby="modules-heading">
        <TabBox tab={<h2 id="modules-heading">{t.modules.heading}</h2>}>
          {backend.status === 'loading' && <p className="text-sm text-muted">{t.modules.loading}</p>}
          {backend.status === 'offline' && isStaticDemo() && <p className="text-sm text-muted">{t.modules.staticUnavailable}</p>}
          {backend.status === 'offline' && !isStaticDemo() && (
            <p className="text-sm text-muted">
              {t.modules.offlineBefore(translateServer(backend.error, t))}{' '}
              <code className={code}>uvicorn app.main:app --reload</code> {t.modules.offlineIn}{' '}
              <code className={code}>backend/</code>.
            </p>
          )}
          {backend.status === 'online' && <ModuleGrid modules={backend.info.modules} />}
        </TabBox>
      </Reveal>
    </div>
  )
}

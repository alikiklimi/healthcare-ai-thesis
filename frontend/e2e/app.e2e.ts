import AxeBuilder from '@axe-core/playwright'
import { expect, type Page, test } from '@playwright/test'
import { syntheticPng } from './images.ts'

const WCAG = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']

const PAGES = ['/', '/diabetes', '/dermatology', '/analytics', '/about'] as const
type PagePath = (typeof PAGES)[number]

async function openApp(page: Page, path: PagePath = '/') {
  await page.goto(`/#${path}`)
  await expect(page.getByRole('status').filter({ hasText: 'API online' })).toBeVisible()
}

/** Opens a page in whatever language the browser locale selects (waits for the backend). */
async function openAppAnyLanguage(page: Page, path: PagePath) {
  await page.goto(`/#${path}`)
  await expect(page.getByRole('status').filter({ hasText: /API online|Το API λειτουργεί/ })).toBeVisible()
}

async function axeSummary(page: Page) {
  // Scan the settled page: mid-fade text would be measured at partial opacity. Disabled buttons are dimmed on purpose.
  await page.waitForFunction("[...document.querySelectorAll('body *:not(:disabled)')].every((el) => getComputedStyle(el).opacity === '1')")
  const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze()
  return violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
}

test.describe('whole page', () => {
  test('loads with the disclaimer and the backend modules', async ({ page }) => {
    await openApp(page)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expect(page.getByRole('complementary', { name: 'Disclaimer' })).toContainText('Not for medical use')
    await expect(page.getByRole('heading', { name: 'Research modules' })).toBeVisible()
  })

  for (const colorScheme of ['light', 'dark'] as const) {
    for (const path of PAGES) {
      test(`${path} has no automatically detectable WCAG 2.2 AA violations (${colorScheme})`, async ({ page }) => {
        await page.emulateMedia({ colorScheme })
        await openApp(page, path)
        await expect(page.getByRole('complementary', { name: 'Disclaimer' })).toBeVisible()
        expect(await axeSummary(page)).toEqual([])
      })
    }
  }

  for (const colorScheme of ['light', 'dark'] as const) {
    test(`results and error messages also pass the scan (${colorScheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme })
      await page.route('**/api/v1/dermatology/analyze', (route) =>
        route.fulfill({ status: 415, json: { detail: 'Only JPEG and PNG images are accepted.' } }),
      )
      await openApp(page, '/diabetes')
      const diabetes = page.getByRole('region', { name: /Diabetes model demo/ })
      await diabetes.getByRole('button', { name: 'Run research model' }).click()
      await expect(diabetes.getByText(/Model: Synthetic/)).toBeVisible()
      await diabetes.getByRole('spinbutton', { name: 'Age (years)' }).fill('5')
      expect(await axeSummary(page)).toEqual([])

      await openApp(page, '/dermatology')
      const derm = page.getByRole('region', { name: /Dermoscopic image demo/ })
      await derm.getByLabel(/Image \(JPEG or PNG/).setInputFiles({ name: 'a.png', mimeType: 'image/png', buffer: syntheticPng() })
      await derm.getByRole('button', { name: 'Check image' }).click()
      await expect(derm.getByRole('alert')).toBeVisible()
      expect(await axeSummary(page)).toEqual([])

      await openApp(page, '/analytics')
      await page.getByRole('img', { name: 'Greece' }).focus()
      expect(await axeSummary(page)).toEqual([])
    })
  }

  test('starts keyboard navigation with a skip link to the main content', async ({ page }) => {
    await openApp(page)
    await page.keyboard.press('Tab')
    const skip = page.getByRole('link', { name: 'Skip to main content' })
    await expect(skip).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.locator('main')).toBeFocused()
    await expect(page).toHaveURL(/#\/$/) // the page address is kept
  })
})

test.describe('light and dark theme', () => {
  test('a saved dark theme applies before the page draws', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'light' })
    // Record the theme at the moment <body> is created: before any script module runs or anything is drawn.
    await page.addInitScript(`
      localStorage.setItem('theme', 'dark')
      new MutationObserver((records, observer) => {
        if (document.body) { window.__themeAtBody = document.documentElement.dataset.theme ?? 'none'; observer.disconnect() }
      }).observe(document, { childList: true, subtree: true })
    `)
    await page.goto('/#/')
    expect(await page.evaluate<string>('window.__themeAtBody')).toBe('dark')
  })

  test('the toggle switches a light system to dark, which passes the scan', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'light' })
    await openApp(page)
    const toggle = page.getByRole('button', { name: 'Dark mode' })
    await toggle.click()
    await expect(toggle).toHaveAttribute('aria-pressed', 'true')
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
    await page.waitForTimeout(300) // icon swap finishes
    expect(await axeSummary(page)).toEqual([])
    await page.reload()
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark') // remembered
  })
})

test.describe('privacy and fonts', () => {
  test('makes no request to another site (fonts are served locally)', async ({ page }) => {
    const hosts = new Set<string>()
    page.on('request', (req) => hosts.add(new URL(req.url()).hostname))
    for (const path of PAGES) await openApp(page, path)
    expect([...hosts]).toEqual(['127.0.0.1'])
  })

  test('uses the self-hosted fonts, Greek included', async ({ page }) => {
    await openApp(page)
    await page.getByRole('group', { name: 'Language' }).getByRole('button', { name: /Ελληνικά/ }).click()
    await page.evaluate('document.fonts.ready')
    const loaded = await page.evaluate<string[]>(
      `[...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family.replaceAll('"', ''))`,
    )
    for (const family of ['Geologica Variable', 'Commissioner Variable', 'Fira Code Variable']) expect(loaded).toContain(family)
  })

  test('everything clickable shows the hand cursor', async ({ page }) => {
    const offenders: string[] = []
    for (const path of PAGES) {
      await openApp(page, path)
      offenders.push(
        ...(await page.evaluate<string[]>(
          `[...document.querySelectorAll('a[href], button:not([disabled]), [role=tab], summary, input[type=file], label[for]')]
             .filter((el) => getComputedStyle(el).cursor !== 'pointer')
             .map((el) => el.outerHTML.slice(0, 80))`,
        )),
      )
    }
    expect(offenders).toEqual([])
  })
})

test.describe('pages and navigation', () => {
  test('the menu moves between pages, and Back returns', async ({ page }) => {
    await openApp(page)
    const menu = page.getByRole('navigation', { name: 'Main' })
    await menu.getByRole('link', { name: 'Diabetes' }).click()
    await expect(page).toHaveURL(/#\/diabetes$/)
    await expect(page).toHaveTitle('Diabetes · Αλικάντζαρος')
    await expect(page.getByRole('heading', { level: 1, name: 'Diabetes' })).toBeFocused()
    await expect(menu.getByRole('link', { name: 'Diabetes' })).toHaveAttribute('aria-current', 'page')

    await menu.getByRole('link', { name: 'Analytics' }).click()
    await expect(page.getByRole('heading', { level: 1, name: 'Analytics' })).toBeVisible()
    await page.goBack()
    await expect(page.getByRole('heading', { level: 1, name: 'Diabetes' })).toBeVisible()
  })

  test('home page cards open their pages', async ({ page }) => {
    await openApp(page)
    await page.getByRole('region', { name: 'What you can try' }).getByRole('link', { name: 'Dermatology' }).click()
    await expect(page.getByRole('heading', { level: 1, name: 'Dermatology' })).toBeVisible()
  })

  test('the heading that receives focus after a page change shows no focus box', async ({ page }) => {
    await openApp(page)
    await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Diabetes' }).focus()
    await page.keyboard.press('Enter') // keyboard use makes the browser show focus rings
    const heading = page.getByRole('heading', { level: 1, name: 'Diabetes' })
    await expect(heading).toBeFocused()
    await expect(heading).toHaveCSS('outline-style', 'none')
  })

  test('pages loaded on demand still receive focus after a page change', async ({ page }) => {
    await openApp(page)
    await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Analytics' }).focus()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('heading', { level: 1, name: 'Analytics' })).toBeFocused()
    await expect(page).toHaveTitle(/ · Αλικάντζαρος$/)
  })

  test('an unknown address shows the not-found page', async ({ page }) => {
    await page.goto('/#/nowhere')
    await expect(page.getByRole('heading', { level: 1, name: 'Page not found' })).toBeVisible()
    await page.getByRole('link', { name: 'Go to the home page' }).click()
    await expect(page.getByRole('heading', { name: 'Research modules' })).toBeVisible()
  })

  for (const locale of ['en-GB', 'el-GR']) {
    test.describe(`phone width (${locale})`, () => {
      test.use({ locale, viewport: { width: 360, height: 740 } })
      for (const path of PAGES) {
        test(`${path} fits without sideways page scrolling, with the whole menu visible`, async ({ page }) => {
          await openAppAnyLanguage(page, path)
          const width = await page.evaluate<number>('document.documentElement.scrollWidth')
          expect(width).toBeLessThanOrEqual(360)
          for (const link of await page.getByRole('navigation').getByRole('link').all()) {
            await expect(link).toBeInViewport({ ratio: 1 })
          }
        })
      }
    })
  }

  test('wide tables scroll inside their own box and can be reached with the keyboard', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 })
    await openApp(page, '/diabetes')
    await page.getByRole('button', { name: /^Show details: Test results/ }).click()
    const box = page.getByRole('region', { name: /test performance by model/ })
    await box.focus()
    await expect(box).toBeFocused()
    await page.keyboard.press('ArrowRight')
    await expect.poll(() => box.evaluate((el) => el.scrollLeft)).toBeGreaterThan(0)
  })
})

test.describe('home page', () => {
  test('home: Try the model opens the diabetes demo', async ({ page }) => {
    await openApp(page)
    await page.getByRole('link', { name: 'Try the model' }).click()
    await expect(page).toHaveURL(/#\/diabetes$/)
    await expect(page.getByRole('heading', { name: 'Diabetes model demo (D5 Pima model)' })).toBeVisible()
  })

  test('home: How it works scrolls to the steps', async ({ page }) => {
    await openApp(page)
    await page.getByRole('button', { name: 'How it works' }).click()
    const heading = page.getByRole('heading', { name: 'How it works, in three steps' })
    await expect(heading).toBeFocused()
    await expect(heading).toBeInViewport()
  })

  test('home: numbers count up to their final values', async ({ page }) => {
    await openApp(page)
    const numbers = page.getByRole('region', { name: 'Key numbers' })
    await numbers.scrollIntoViewIfNeeded()
    await expect(numbers.getByText('10,015', { exact: true }).first()).toBeVisible({ timeout: 3000 })
  })

  test.describe('with reduced motion', () => {
    test.use({ reducedMotion: 'reduce' })

    test('home with reduced motion: everything visible at once', async ({ page }) => {
      await page.goto('/#/')
      await expect(page.getByText('10,015', { exact: true }).first()).toBeVisible()
      const opacities = await page.evaluate<string[]>("[...document.querySelectorAll('main section')].map((el) => getComputedStyle(el).opacity)")
      expect(opacities.length).toBeGreaterThan(0)
      expect(new Set(opacities)).toEqual(new Set(['1']))
      const transform = await page.evaluate<string>("getComputedStyle(document.querySelector('[data-highlight-block]')).transform")
      expect(['none', 'matrix(1, 0, 0, 1, 0, 0)']).toContain(transform)
      await expect(page.locator('[data-card-bar]')).toHaveCSS('transform', 'none')
    })
  })
})

test.describe('about page', () => {
  test('about: datasets are cards on phones and a table on wide screens', async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 800 })
    await openApp(page, '/about')
    const cards = page.getByRole('list', { name: 'Datasets used by the prototype' })
    await expect(cards).toBeVisible()
    await expect(page.locator('main table')).toBeHidden()
    await page.setViewportSize({ width: 1280, height: 800 })
    await expect(cards).toBeHidden()
    await expect(page.locator('main table')).toBeVisible()
  })
})

test.describe('diabetes demo (synthetic parameters)', () => {
  test('scores the default example through the real API', async ({ page }) => {
    await openApp(page, '/diabetes')
    const demo = page.getByRole('region', { name: /Diabetes model demo/ })
    await demo.getByRole('button', { name: 'Run research model' }).click()
    await expect(demo.getByText('Model: Synthetic e2e parameters (e2e-0)')).toBeVisible()
    await expect(demo).toContainText('not a probability or a risk estimate')
    await expect(demo).not.toContainText('%')
    const meter = demo.getByRole('meter')
    await expect(meter).toBeVisible()
    const now = Number(await meter.getAttribute('aria-valuenow'))
    expect(now).toBeGreaterThanOrEqual(0)
    expect(now).toBeLessThanOrEqual(1)
  })

  test('diabetes: details open with the keyboard', async ({ page }) => {
    await openApp(page, '/diabetes')
    const button = page.getByRole('button', { name: /^Show details: Test results/ })
    await button.focus()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('table').first()).toBeVisible()
    await expect(page.getByRole('button', { name: /^Hide details: Test results/ })).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('table')).toHaveCount(0)
  })

  test('blocks out-of-range input before it reaches the API', async ({ page }) => {
    await openApp(page, '/diabetes')
    const demo = page.getByRole('region', { name: /Diabetes model demo/ })
    const age = demo.getByRole('spinbutton', { name: 'Age (years)' })
    await age.fill('5')
    await expect(age).toHaveAttribute('aria-invalid', 'true')
    await expect(age).toHaveAccessibleDescription('Must be between 21 and 120')
    await expect(demo.getByRole('button', { name: 'Run research model' })).toBeDisabled()
  })

  test('explains when the model is unavailable', async ({ page }) => {
    // The real backend's 503 path is covered by backend/tests; here the UI handling of it.
    await page.route('**/api/v1/diabetes/d5/predict', (route) =>
      route.fulfill({ status: 503, json: { detail: 'The research model is not available.' } }),
    )
    await openApp(page, '/diabetes')
    const demo = page.getByRole('region', { name: /Diabetes model demo/ })
    await demo.getByRole('button', { name: 'Run research model' }).click()
    await expect(demo.getByRole('alert')).toHaveText('The research model is not available.')
  })
})

test.describe('dermatology upload (synthetic images)', () => {
  test('accepts a valid PNG without storing it', async ({ page }) => {
    await openApp(page, '/dermatology')
    const demo = page.getByRole('region', { name: /Dermoscopic image demo/ })
    await demo.getByLabel(/Image \(JPEG or PNG/).setInputFiles({
      name: 'synthetic.png', mimeType: 'image/png', buffer: syntheticPng(),
    })
    await expect(demo.getByRole('img', { name: /Preview of the selected image/ })).toBeVisible()
    await demo.getByRole('button', { name: 'Check image' }).click()
    await expect(demo).toContainText('image/png, 64×48 px')
    await expect(demo).toContainText('Stored on the server: no')
  })

  test('shows the seven scores of the (synthetic) model, accessibly, in both languages', async ({ page }) => {
    await openApp(page, '/dermatology')
    const demo = page.getByRole('region', { name: /Dermoscopic image demo/ })
    await demo.getByLabel(/Image \(JPEG or PNG/).setInputFiles({
      name: 'synthetic.png', mimeType: 'image/png', buffer: syntheticPng(256, 256),
    })
    await demo.getByRole('button', { name: 'Check image' }).click()
    const table = demo.getByRole('table', { name: /Model scores for the 7 classes/ })
    await expect(table.getByRole('row')).toHaveCount(8) // header + 7 classes
    await expect(demo).toContainText('Highest model score:')
    await expect(demo).toContainText('ResNet-18 research model (HAM10000)')
    await expect(demo).toContainText('Stored on the server: no')
    expect(await axeSummary(page)).toEqual([])

    await page.getByRole('group', { name: 'Language' }).getByRole('button', { name: /Ελληνικά/ }).click()
    await expect(page.getByRole('table', { name: /Βαθμολογίες του μοντέλου/ }).getByRole('row')).toHaveCount(8)
  })

  test('dermatology: a dropped image is checked like a chosen one', async ({ page }) => {
    await openApp(page, '/dermatology')
    const demo = page.getByRole('region', { name: /Dermoscopic image demo/ })
    const bytes = [...syntheticPng()]
    const dataTransfer = await page.evaluateHandle(
      `(() => { const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(${JSON.stringify(bytes)})], 'dropped.png', { type: 'image/png' })); return dt })()`,
    )
    const zone = demo.locator('label').filter({ hasText: 'Drop an image here, or choose a file' })
    await zone.dispatchEvent('dragenter', { dataTransfer })
    await expect(zone).toHaveAttribute('data-dragging', 'true')
    await zone.dispatchEvent('drop', { dataTransfer })
    await expect(zone).not.toHaveAttribute('data-dragging')
    await expect(demo.getByRole('img', { name: /Preview of the selected image/ })).toBeVisible()
    await demo.getByRole('button', { name: 'Check image' }).click()
    await expect(demo).toContainText('image/png, 64×48 px')
  })

  test('the server rejects a file that only claims to be a PNG', async ({ page }) => {
    await openApp(page, '/dermatology')
    const demo = page.getByRole('region', { name: /Dermoscopic image demo/ })
    await demo.getByLabel(/Image \(JPEG or PNG/).setInputFiles({
      name: 'fake.png', mimeType: 'image/png', buffer: Buffer.from('not an image at all'),
    })
    await demo.getByRole('button', { name: 'Check image' }).click()
    await expect(demo.getByRole('alert')).toHaveText('The file could not be read as an image.')
  })

  test('rejects images that are too small or too large', async ({ page }) => {
    await openApp(page, '/dermatology')
    const demo = page.getByRole('region', { name: /Dermoscopic image demo/ })
    const input = demo.getByLabel(/Image \(JPEG or PNG/)
    await input.setInputFiles({ name: 'tiny.png', mimeType: 'image/png', buffer: syntheticPng(8, 8) })
    await demo.getByRole('button', { name: 'Check image' }).click()
    await expect(demo.getByRole('alert')).toContainText('Image dimensions must be between 32 and 4096')

    await input.setInputFiles({ name: 'big.png', mimeType: 'image/png', buffer: Buffer.alloc(5 * 1024 * 1024 + 1) })
    await expect(input).toHaveAccessibleDescription('The image must be at most 5 MB.')
    await expect(demo.getByRole('button', { name: 'Check image' })).toBeDisabled()
  })
})

test.describe('results and analytics', () => {
  test('dataset tabs work with the arrow keys', async ({ page }) => {
    await openApp(page, '/diabetes')
    const tabs = page.getByRole('tablist').getByRole('tab')
    await tabs.first().click()
    await page.keyboard.press('ArrowRight')
    await expect(tabs.nth(1)).toBeFocused()
    await expect(tabs.nth(1)).toHaveAttribute('aria-selected', 'true')
  })

  test.describe('analytics with reduced motion', () => {
    test.use({ reducedMotion: 'reduce' })

    test('analytics with reduced motion: charts are fully drawn at once', async ({ page }) => {
      await page.goto('/#/analytics')
      const figures = page.locator('main figure')
      await expect(figures.first()).toBeVisible()
      const states = await page.evaluate<(string | null)[]>("[...document.querySelectorAll('main figure')].map((f) => f.getAttribute('data-chart-drawn'))")
      expect(states.length).toBeGreaterThan(0)
      expect(new Set(states)).toEqual(new Set(['true']))
      const dash = await page.evaluate<string[]>("[...document.querySelectorAll('main figure path[fill=\"none\"]')].map((p) => getComputedStyle(p).strokeDasharray)")
      expect(new Set(dash)).toEqual(new Set(['none']))
    })
  })

  test('analytics: charts finish drawing when scrolled into view', async ({ page }) => {
    await openApp(page, '/analytics')
    const last = page.locator('main figure').last()
    await last.scrollIntoViewIfNeeded()
    await expect(last).toHaveAttribute('data-chart-drawn', 'true', { timeout: 4000 })
  })

  test('weekly charts can be read with the keyboard', async ({ page }) => {
    await openApp(page, '/analytics')
    const chart = page.getByRole('img', { name: 'Greece' })
    await chart.focus()
    await expect(page.getByRole('tooltip').first()).toContainText('week ending')
    await page.keyboard.press('ArrowLeft')
    await expect(page.getByRole('tooltip').first()).toContainText('≈')
  })
})

test.describe('Greek (browser set to Greek)', () => {
  test.use({ locale: 'el-GR' })

  test('opens in Greek, scores through the API and passes the scan', async ({ page }) => {
    await page.goto('/#/diabetes')
    await expect(page.locator('html')).toHaveAttribute('lang', 'el')
    await expect(page.getByRole('status').filter({ hasText: 'Το API λειτουργεί' })).toBeVisible()
    const demo = page.getByRole('region', { name: /Επίδειξη μοντέλου διαβήτη/ })
    await demo.getByRole('button', { name: 'Εκτέλεση ερευνητικού μοντέλου' }).click()
    await expect(demo).toContainText('δεν είναι πιθανότητα ούτε εκτίμηση κινδύνου')
    await expect(demo).toContainText(/Βαθμολογία μοντέλου:\s*\d,\d\d/) // Greek decimal comma
    expect(await axeSummary(page)).toEqual([])
  })

  for (const path of PAGES) {
    test(`${path} in Greek: Greek menu and title, and passes the scan`, async ({ page }) => {
      await page.goto(`/#${path}`)
      await expect(page.getByRole('navigation', { name: 'Κύρια' }).getByRole('link', { name: 'Αρχική' })).toBeVisible()
      await expect(page.getByRole('complementary', { name: 'Αποποίηση ευθύνης' })).toBeVisible()
      if (path !== '/') await expect(page).toHaveTitle(/ · Αλικάντζαρος$/)
      expect(await axeSummary(page)).toEqual([])
    })
  }

  test('translates server errors and can switch to English', async ({ page }) => {
    await page.goto('/#/dermatology')
    const derm = page.getByRole('region', { name: /Επίδειξη δερματοσκοπικής εικόνας/ })
    await derm.getByLabel(/Εικόνα \(JPEG ή PNG/).setInputFiles({
      name: 'fake.png', mimeType: 'image/png', buffer: Buffer.from('not an image at all'),
    })
    await derm.getByRole('button', { name: 'Έλεγχος εικόνας' }).click()
    await expect(derm.getByRole('alert')).toHaveText('Το αρχείο δεν μπόρεσε να διαβαστεί ως εικόνα.')
    await page.getByRole('group', { name: 'Γλώσσα' }).getByRole('button', { name: /English/ }).click()
    await expect(page.locator('html')).toHaveAttribute('lang', 'en')
    const dermEn = page.getByRole('region', { name: /Dermoscopic image demo/ }) // the section name follows the language
    await expect(dermEn.getByRole('alert')).toHaveText('The file could not be read as an image.')
  })
})

test.describe('WP10 accessibility pass: reflow, text spacing and keyboard focus', () => {
  // WCAG 1.4.12 text-spacing values (line height 1.5, letter 0.12em, word 0.16em, paragraph 2em).
  const SPACING = '* { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; } p { margin-bottom: 2em !important; }'

  for (const lang of ['en', 'el'] as const) {
    test(`every page reflows at 320 px with user text spacing (${lang})`, async ({ page }) => {
      await page.addInitScript((l) => localStorage.setItem('lang', l), lang)
      await page.setViewportSize({ width: 320, height: 800 })
      for (const path of PAGES) {
        await openAppAnyLanguage(page, path)
        await page.addStyleTag({ content: SPACING })
        // WCAG 1.4.10 / 1.4.12: no horizontal scrolling, nothing pushed off the side.
        await expect.poll(() => page.evaluate('document.documentElement.scrollWidth'), { message: path }).toBe(320)
      }
    })
  }

  test('dermatology with the keyboard only: focus is never lost and lands on the result', async ({ page }) => {
    await openApp(page, '/dermatology')
    const demo = page.getByRole('region', { name: /Dermoscopic image demo/ })
    const input = demo.getByLabel(/Image \(JPEG or PNG/)
    await input.focus()
    await input.setInputFiles({ name: 'synthetic.png', mimeType: 'image/png', buffer: syntheticPng(256, 256) })
    await page.keyboard.press('Tab')
    await expect(demo.getByRole('button', { name: 'Check image' })).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(demo.getByRole('heading', { name: 'Research pipeline output' })).toBeFocused()
    await expect(demo.getByRole('table', { name: /Model scores/ })).toBeVisible()
  })

  test('diabetes demo: focus moves from the button to the result', async ({ page }) => {
    await openApp(page, '/diabetes')
    const demo = page.getByRole('region', { name: /Diabetes model demo/ })
    await demo.getByRole('button', { name: 'Run research model' }).focus()
    await page.keyboard.press('Enter')
    await expect(demo.getByRole('heading', { level: 3 }).first()).toBeFocused()
  })
})

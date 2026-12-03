import AxeBuilder from '@axe-core/playwright'
import { expect, type Page, test } from '@playwright/test'
import { syntheticPng } from './images.ts'

const WCAG = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']

async function openApp(page: Page) {
  await page.goto('/')
  await expect(page.getByRole('status').filter({ hasText: 'API online' })).toBeVisible()
}

test.describe('whole page', () => {
  test('loads with the disclaimer and the backend modules', async ({ page }) => {
    await openApp(page)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expect(page.getByRole('complementary', { name: 'Disclaimer' })).toContainText('Not for medical use')
    await expect(page.getByRole('heading', { name: 'Research modules' })).toBeVisible()
  })

  for (const colorScheme of ['light', 'dark'] as const) {
    test(`has no automatically detectable WCAG 2.2 AA violations (${colorScheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme })
      await openApp(page)
      const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze()
      const summary = violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
      expect(summary).toEqual([])
    })
  }

  for (const colorScheme of ['light', 'dark'] as const) {
    test(`results and error messages also pass the scan (${colorScheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme })
      await page.route('**/api/v1/dermatology/analyze', (route) =>
        route.fulfill({ status: 415, json: { detail: 'Only JPEG and PNG images are accepted.' } }),
      )
      await openApp(page)
      const diabetes = page.getByRole('region', { name: /Diabetes model demo/ })
      await diabetes.getByRole('button', { name: 'Run research model' }).click()
      await expect(diabetes.getByText(/Model: Synthetic/)).toBeVisible()
      await diabetes.getByRole('spinbutton', { name: 'Age (years)' }).fill('5')
      const derm = page.getByRole('region', { name: /Dermoscopic image demo/ })
      await derm.getByLabel(/Image \(JPEG or PNG/).setInputFiles({ name: 'a.png', mimeType: 'image/png', buffer: syntheticPng() })
      await derm.getByRole('button', { name: 'Check image' }).click()
      await expect(derm.getByRole('alert')).toBeVisible()
      await page.getByRole('img', { name: 'Greece' }).focus()
      const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze()
      const summary = violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
      expect(summary).toEqual([])
    })
  }

  test('starts keyboard navigation with a skip link to the main content', async ({ page }) => {
    await openApp(page)
    await page.keyboard.press('Tab')
    const skip = page.getByRole('link', { name: 'Skip to main content' })
    await expect(skip).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page).toHaveURL(/#main$/)
  })
})

test.describe('diabetes demo (synthetic parameters)', () => {
  test('scores the default example through the real API', async ({ page }) => {
    await openApp(page)
    const demo = page.getByRole('region', { name: /Diabetes model demo/ })
    await demo.getByRole('button', { name: 'Run research model' }).click()
    await expect(demo.getByText('Model: Synthetic e2e parameters (e2e-0)')).toBeVisible()
    await expect(demo).toContainText('not a probability or a risk estimate')
    await expect(demo).not.toContainText('%')
  })

  test('blocks out-of-range input before it reaches the API', async ({ page }) => {
    await openApp(page)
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
    await openApp(page)
    const demo = page.getByRole('region', { name: /Diabetes model demo/ })
    await demo.getByRole('button', { name: 'Run research model' }).click()
    await expect(demo.getByRole('alert')).toHaveText('The research model is not available.')
  })
})

test.describe('dermatology upload (synthetic images)', () => {
  test('accepts a valid PNG without storing it', async ({ page }) => {
    await openApp(page)
    const demo = page.getByRole('region', { name: /Dermoscopic image demo/ })
    await demo.getByLabel(/Image \(JPEG or PNG/).setInputFiles({
      name: 'synthetic.png', mimeType: 'image/png', buffer: syntheticPng(),
    })
    await expect(demo.getByRole('img', { name: /Preview of the selected image/ })).toBeVisible()
    await demo.getByRole('button', { name: 'Check image' }).click()
    await expect(demo).toContainText('image/png, 64×48 px')
    await expect(demo).toContainText('Stored on the server: no')
  })

  test('the server rejects a file that only claims to be a PNG', async ({ page }) => {
    await openApp(page)
    const demo = page.getByRole('region', { name: /Dermoscopic image demo/ })
    await demo.getByLabel(/Image \(JPEG or PNG/).setInputFiles({
      name: 'fake.png', mimeType: 'image/png', buffer: Buffer.from('not an image at all'),
    })
    await demo.getByRole('button', { name: 'Check image' }).click()
    await expect(demo.getByRole('alert')).toHaveText('The file could not be read as an image.')
  })

  test('rejects images that are too small or too large', async ({ page }) => {
    await openApp(page)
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
    await openApp(page)
    const tabs = page.getByRole('tablist').getByRole('tab')
    await tabs.first().click()
    await page.keyboard.press('ArrowRight')
    await expect(tabs.nth(1)).toBeFocused()
    await expect(tabs.nth(1)).toHaveAttribute('aria-selected', 'true')
  })

  test('weekly charts can be read with the keyboard', async ({ page }) => {
    await openApp(page)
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
    await page.goto('/')
    await expect(page.locator('html')).toHaveAttribute('lang', 'el')
    await expect(page.getByRole('status').filter({ hasText: 'Το API λειτουργεί' })).toBeVisible()
    const demo = page.getByRole('region', { name: /Επίδειξη μοντέλου διαβήτη/ })
    await demo.getByRole('button', { name: 'Εκτέλεση ερευνητικού μοντέλου' }).click()
    await expect(demo).toContainText('δεν είναι πιθανότητα ούτε εκτίμηση κινδύνου')
    await expect(demo).toContainText(/Βαθμολογία μοντέλου: \d,\d\d/) // Greek decimal comma
    const { violations } = await new AxeBuilder({ page }).withTags(WCAG).analyze()
    expect(violations.map((v) => v.id)).toEqual([])
  })

  test('translates server errors and can switch to English', async ({ page }) => {
    await page.goto('/')
    const derm = page.getByRole('region', { name: /Επίδειξη δερματοσκοπικής εικόνας/ })
    await derm.getByLabel(/Εικόνα \(JPEG ή PNG/).setInputFiles({
      name: 'fake.png', mimeType: 'image/png', buffer: Buffer.from('not an image at all'),
    })
    await derm.getByRole('button', { name: 'Έλεγχος εικόνας' }).click()
    await expect(derm.getByRole('alert')).toHaveText('Το αρχείο δεν μπόρεσε να διαβαστεί ως εικόνα.')
    await page.getByRole('group', { name: 'Γλώσσα' }).getByRole('button', { name: 'English' }).click()
    await expect(page.locator('html')).toHaveAttribute('lang', 'en')
    const dermEn = page.getByRole('region', { name: /Dermoscopic image demo/ }) // the section name follows the language
    await expect(dermEn.getByRole('alert')).toHaveText('The file could not be read as an image.')
  })
})

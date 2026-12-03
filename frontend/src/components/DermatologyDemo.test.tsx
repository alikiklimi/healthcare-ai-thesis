import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { MAX_IMAGE_BYTES, validateImageFile } from '../lib/imageUpload'
import type { DermatologyAnalysis } from '../lib/types'
import { DermatologyDemo } from './DermatologyDemo'

const placeholder: DermatologyAnalysis = {
  image: { media_type: 'image/png', width: 64, height: 48 },
  model: { name: 'Placeholder (no trained model)', version: 'placeholder-0', is_placeholder: true },
  predicted_class: null,
  class_scores: [],
  labels: ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc'],
  message: 'No trained dermatology model is connected yet.',
  image_retained: false,
  disclaimer: 'Educational research prototype only. Not a diagnosis.',
}

const png = () => new File([new Uint8Array([0x89, 0x50, 0x4e, 0x47])], 'lesion.png', { type: 'image/png' })
const fileInput = () => screen.getByLabelText(/image \(jpeg or png/i)
const submit = () => screen.getByRole('button', { name: /check image/i })

beforeEach(() => {
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: vi.fn(() => 'blob:preview'), revokeObjectURL: vi.fn() }))
})

describe('validateImageFile', () => {
  it('accepts JPEG/PNG within the limit and rejects everything else', () => {
    expect(validateImageFile({ type: 'image/png', size: 10 })).toBeNull()
    expect(validateImageFile({ type: 'image/jpeg', size: MAX_IMAGE_BYTES })).toBeNull()
    expect(validateImageFile({ type: 'image/gif', size: 10 })).toMatch(/JPEG or PNG/)
    expect(validateImageFile({ type: '', size: 10 })).toMatch(/JPEG or PNG/)
    expect(validateImageFile({ type: 'image/png', size: 0 })).toMatch(/empty/)
    expect(validateImageFile({ type: 'image/png', size: MAX_IMAGE_BYTES + 1 })).toMatch(/at most 5 MB/)
  })
})

describe('DermatologyDemo', () => {
  it('shows the privacy notice and keeps submit disabled until an image is chosen', () => {
    vi.stubGlobal('fetch', vi.fn())
    render(<DermatologyDemo />)
    expect(screen.getByText(/not stored/i)).toBeInTheDocument()
    expect(screen.getByText(/not a diagnosis/i)).toBeInTheDocument()
    expect(submit()).toBeDisabled()
  })

  it('posts the raw image bytes and shows the placeholder without any class or score', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(placeholder)))
    vi.stubGlobal('fetch', fetchMock)
    render(<DermatologyDemo />)

    const file = png()
    await userEvent.upload(fileInput(), file)
    expect(screen.getByRole('img', { name: /preview/i })).toHaveAttribute('src', 'blob:preview')
    await userEvent.click(submit())

    expect(await screen.findByText(placeholder.message)).toBeInTheDocument()
    expect(screen.getByText(/64×48 px/)).toBeInTheDocument()
    expect(screen.getByText(placeholder.disclaimer)).toBeInTheDocument()
    expect(screen.queryByText(/%/)).not.toBeInTheDocument()

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/v1/dermatology/analyze')
    expect(init.method).toBe('POST')
    expect(init.headers['Content-Type']).toBe('image/png')
    expect(init.body).toBe(file)
  })

  it('rejects a non-image file in the browser without calling the backend', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    render(<DermatologyDemo />)

    const user = userEvent.setup({ applyAccept: false })
    await user.upload(fileInput(), new File(['hello'], 'notes.txt', { type: 'text/plain' }))

    expect(screen.getByText('Choose a JPEG or PNG image.')).toBeInTheDocument()
    expect(fileInput()).toHaveAttribute('aria-invalid', 'true')
    expect(submit()).toBeDisabled()
    expect(fetchMock).not.toHaveBeenCalled()
    expect(URL.createObjectURL).not.toHaveBeenCalled()
  })

  it('shows the backend reason when the server rejects the image', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: 'The image is damaged or incomplete.' }), { status: 422 }),
      ),
    )
    render(<DermatologyDemo />)
    await userEvent.upload(fileInput(), png())
    await userEvent.click(submit())
    expect(await screen.findByRole('alert')).toHaveTextContent('The image is damaged or incomplete.')
  })

  it('is disabled with an explanation in the static demo', () => {
    vi.stubEnv('VITE_DEMO_MODE', 'static')
    render(<DermatologyDemo />)
    expect(screen.getByText(/not available in this static demo/i)).toBeInTheDocument()
    expect(fileInput()).toBeDisabled()
    expect(submit()).toBeDisabled()
  })

  describe('drag and drop', () => {
    const zone = () => screen.getByText('Drop an image here, or choose a file').closest('label')!
    const txt = () => new File(['hello'], 'notes.txt', { type: 'text/plain' })

    it('checks a dropped image like a chosen one', () => {
      vi.stubGlobal('fetch', vi.fn())
      render(<DermatologyDemo />)
      fireEvent.drop(zone(), { dataTransfer: { files: [png()] } })
      expect(screen.getByRole('img', { name: /preview/i })).toBeInTheDocument()
      expect(submit()).toBeEnabled()
    })

    it('uses only the first dropped file, with the same validation', () => {
      vi.stubGlobal('fetch', vi.fn())
      render(<DermatologyDemo />)
      fireEvent.drop(zone(), { dataTransfer: { files: [txt(), png()] } })
      expect(screen.queryByRole('img', { name: /preview/i })).not.toBeInTheDocument()
      expect(fileInput()).toHaveAccessibleDescription(/JPEG or PNG/)
      expect(submit()).toBeDisabled()
    })

    it('highlights while a file is held over it', () => {
      render(<DermatologyDemo />)
      fireEvent.dragOver(zone(), { dataTransfer: { files: [] } })
      expect(zone()).toHaveAttribute('data-dragging')
      fireEvent.dragLeave(zone())
      expect(zone()).not.toHaveAttribute('data-dragging')
    })

    it('keeps the highlight while the pointer crosses its own text', () => {
      render(<DermatologyDemo />)
      const text = screen.getByText('Drop an image here, or choose a file')
      fireEvent.dragEnter(zone(), { dataTransfer: { files: [] } })
      fireEvent.dragEnter(text, { dataTransfer: { files: [] } }) // pointer moves onto the zone's text
      fireEvent.dragLeave(zone()) // …which leaves the zone element itself
      expect(zone()).toHaveAttribute('data-dragging')
      fireEvent.dragLeave(text) // pointer leaves the zone
      expect(zone()).not.toHaveAttribute('data-dragging')
    })

    it('shows a disabled check button as clearly inactive, not faded', () => {
      render(<DermatologyDemo />)
      expect(submit()).toBeDisabled()
      expect(submit().className).toContain('disabled:bg-sunken')
      expect(submit().className).not.toContain('disabled:opacity-50')
    })

    it('ignores drops in the static demo', () => {
      vi.stubEnv('VITE_DEMO_MODE', 'static')
      const fetchMock = vi.fn()
      vi.stubGlobal('fetch', fetchMock)
      render(<DermatologyDemo />)
      fireEvent.drop(zone(), { dataTransfer: { files: [png()] } })
      expect(screen.queryByRole('img', { name: /preview/i })).not.toBeInTheDocument()
      expect(fetchMock).not.toHaveBeenCalled()
    })
  })
})

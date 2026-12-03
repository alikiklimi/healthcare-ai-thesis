import { describe, expect, it } from 'vitest'
import { href, parseHash } from './router'

describe('parseHash', () => {
  it.each([
    ['', '/'],
    ['#', '/'],
    ['#/', '/'],
    ['#/diabetes', '/diabetes'],
    ['#/diabetes/', '/diabetes'],
    ['#/analytics', '/analytics'],
    ['#/dermatology', '/dermatology'],
    ['#/about', '/about'],
    ['#main', '/'], // a plain in-page anchor is not a page address
  ])('%s → %s', (hash, route) => {
    expect(parseHash(hash)).toBe(route)
  })

  it.each(['#/nowhere', '#/diabetes/extra', '#/Diabetes'])('%s is unknown', (hash) => {
    expect(parseHash(hash)).toBeNull()
  })

  it('builds hash links', () => {
    expect(href('/')).toBe('#/')
    expect(href('/analytics')).toBe('#/analytics')
  })
})

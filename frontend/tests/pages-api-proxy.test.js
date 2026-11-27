import assert from 'node:assert/strict'
import { test } from 'node:test'

import { onRequest } from '../functions/api/v1/[[path]].js'

const backendOrigin = 'https://learning-tracker-api.onrender.com'

test('proxies API methods, query strings, body, cookies, origin, and CSRF headers', async () => {
  const request = new Request(
    'https://learning-tracker.pages.dev/api/v1/study-sessions?study_date=2026-11-28',
    {
      method: 'POST',
      headers: {
        Cookie: 'learning_tracker_session=session-value',
        Origin: 'https://learning-tracker.pages.dev',
        'X-CSRF-Token': 'csrf-value',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ title: 'Test session' }),
    },
  )
  let capturedRequest
  let capturedOptions

  const originalFetch = globalThis.fetch
  globalThis.fetch = async (upstreamRequest, options) => {
    capturedRequest = upstreamRequest
    capturedOptions = options
    return new Response('created', { status: 201 })
  }

  try {
    const response = await onRequest({
      request,
      env: { BACKEND_ORIGIN: backendOrigin },
    })

    assert.equal(response.status, 201)
    assert.equal(
      capturedRequest.url,
      `${backendOrigin}/api/v1/study-sessions?study_date=2026-11-28`,
    )
    assert.equal(capturedRequest.method, 'POST')
    assert.equal(
      capturedRequest.headers.get('cookie'),
      'learning_tracker_session=session-value',
    )
    assert.equal(
      capturedRequest.headers.get('origin'),
      'https://learning-tracker.pages.dev',
    )
    assert.equal(capturedRequest.headers.get('x-csrf-token'), 'csrf-value')
    assert.deepEqual(await capturedRequest.json(), { title: 'Test session' })
    assert.equal(capturedOptions.cache, 'no-store')
    assert.equal(response.headers.get('cache-control'), 'no-store')
    assert.equal(response.headers.get('cdn-cache-control'), 'no-store')
    assert.equal(
      response.headers.get('cloudflare-cdn-cache-control'),
      'no-store',
    )
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('preserves multiple Set-Cookie headers and disables response caching', async () => {
  const request = new Request('https://learning-tracker.pages.dev/api/v1/auth/login')
  const upstreamHeaders = new Headers({
    'Cache-Control': 'public, max-age=600',
  })
  upstreamHeaders.append('Set-Cookie', 'first=value; Path=/; HttpOnly')
  upstreamHeaders.append('Set-Cookie', 'second=value; Path=/; HttpOnly')

  const originalFetch = globalThis.fetch
  globalThis.fetch = async () =>
    new Response('ok', { headers: upstreamHeaders })

  try {
    const response = await onRequest({
      request,
      env: { BACKEND_ORIGIN: backendOrigin },
    })

    assert.deepEqual(response.headers.getSetCookie(), [
      'first=value; Path=/; HttpOnly',
      'second=value; Path=/; HttpOnly',
    ])
    assert.equal(response.headers.get('cache-control'), 'no-store')
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('does not proxy non-API paths or expose upstream failures', async () => {
  const originalFetch = globalThis.fetch
  globalThis.fetch = async () => {
    throw new Error('upstream failure detail')
  }

  try {
    const notApi = await onRequest({
      request: new Request('https://learning-tracker.pages.dev/dashboard'),
      env: { BACKEND_ORIGIN: backendOrigin },
    })
    assert.equal(notApi.status, 404)

    const unavailable = await onRequest({
      request: new Request('https://learning-tracker.pages.dev/api/v1/health'),
      env: { BACKEND_ORIGIN: backendOrigin },
    })
    assert.equal(unavailable.status, 502)
    assert.equal(await unavailable.text(), '{"detail":"Backend temporarily unavailable."}')
  } finally {
    globalThis.fetch = originalFetch
  }
})

test('rejects missing, non-HTTPS, and non-origin backend configuration', async () => {
  const request = new Request('https://learning-tracker.pages.dev/api/v1/health')

  for (const value of [
    undefined,
    'http://learning-tracker-api.onrender.com',
    `${backendOrigin}/api`,
  ]) {
    const response = await onRequest({
      request,
      env: { BACKEND_ORIGIN: value },
    })
    assert.equal(response.status, 500)
    assert.doesNotMatch(await response.text(), /onrender|api/)
  }
})

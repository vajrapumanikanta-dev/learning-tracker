const API_PREFIX = '/api/v1'

function errorResponse(status, detail) {
  return new Response(JSON.stringify({ detail }), {
    status,
    headers: {
      'Cache-Control': 'no-store',
      'CDN-Cache-Control': 'no-store',
      'Cloudflare-CDN-Cache-Control': 'no-store',
      'Content-Type': 'application/json; charset=utf-8',
    },
  })
}

function responseHeaders(source) {
  const headers = new Headers(source)
  const cookies =
    typeof source.getAll === 'function'
      ? source.getAll('Set-Cookie')
      : typeof source.getSetCookie === 'function'
        ? source.getSetCookie()
        : []

  headers.delete('Set-Cookie')
  for (const cookie of cookies) {
    headers.append('Set-Cookie', cookie)
  }

  headers.set('Cache-Control', 'no-store')
  headers.set('CDN-Cache-Control', 'no-store')
  headers.set('Cloudflare-CDN-Cache-Control', 'no-store')
  return headers
}

export async function onRequest({ request, env }) {
  const incomingUrl = new URL(request.url)
  if (
    incomingUrl.pathname !== API_PREFIX &&
    !incomingUrl.pathname.startsWith(`${API_PREFIX}/`)
  ) {
    return errorResponse(404, 'Not found.')
  }

  let backendUrl
  try {
    backendUrl = new URL(env?.BACKEND_ORIGIN)
  } catch {
    return errorResponse(500, 'API proxy is not configured.')
  }

  if (
    backendUrl.protocol !== 'https:' ||
    backendUrl.username ||
    backendUrl.password ||
    backendUrl.pathname !== '/' ||
    backendUrl.search ||
    backendUrl.hash
  ) {
    return errorResponse(500, 'API proxy is not configured.')
  }

  const upstreamUrl = new URL(
    `${incomingUrl.pathname}${incomingUrl.search}`,
    backendUrl.origin,
  )

  try {
    const upstreamRequest = new Request(upstreamUrl, request)
    const upstreamResponse = await fetch(upstreamRequest, {
      cache: 'no-store',
    })

    return new Response(upstreamResponse.body, {
      status: upstreamResponse.status,
      statusText: upstreamResponse.statusText,
      headers: responseHeaders(upstreamResponse.headers),
    })
  } catch {
    return errorResponse(502, 'Backend temporarily unavailable.')
  }
}

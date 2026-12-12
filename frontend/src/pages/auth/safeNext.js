// After login, go back to the page the person wanted (only paths on our own site, never another website)
export function safeNext(params) {
  const next = params.get('next')
  return next && next.startsWith('/') && !next.startsWith('//') ? next : null
}

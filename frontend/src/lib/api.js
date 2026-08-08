// Thin fetch wrappers around the backend.
//
// URLs are resolved relative to the app's mount point (document.baseURI), so
// the same bundle works at "/" in local dev and under "/tagsmith/" behind the
// ingress that strips the prefix. Never use root-absolute "/api/..." paths —
// those would ignore the mount prefix.
function mountUrl(path) {
  return new URL(path, document.baseURI)
}

export async function getConfig() {
  const r = await fetch(mountUrl('api/config'))
  if (!r.ok) throw new Error('config failed')
  return r.json()
}

export async function getTags() {
  const r = await fetch(mountUrl('api/tags'))
  if (!r.ok) throw new Error('tags failed')
  return r.json()
}

export async function lint(script) {
  const r = await fetch(mountUrl('api/lint'), {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ script }),
  })
  if (!r.ok) throw new Error('lint failed')
  return r.json()
}

// Returns an object URL for the synthesized audio plus whether it was live.
export async function synth(text, variant) {
  const r = await fetch(mountUrl('api/synth'), {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ text, variant }),
  })
  if (!r.ok) throw new Error('synth failed')
  const blob = await r.blob()
  return {
    url: URL.createObjectURL(blob),
    live: r.headers.get('X-Tagsmith-Live') === 'true',
  }
}

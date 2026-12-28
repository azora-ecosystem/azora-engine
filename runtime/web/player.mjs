import createApplication from './application.mjs'
import { Platform } from './platform.mjs'

const canvas = document.querySelector('canvas'),
  status = document.querySelector('output')
let session
function error(reason) {
  console.error(reason)
  status.textContent = reason.message || String(reason)
  session?.platform.stop()
}
async function load() {
  status.textContent = 'Loading…'
  const active = session
  if (active) {
    active.platform.stop()
    await active.done
  }
  if (!navigator.gpu || !WebAssembly.Suspending)
    throw Error('This game requires WebGPU and WebAssembly JSPI on HTTPS or localhost.')
  const adapter = await navigator.gpu.requestAdapter()
  if (!adapter) throw Error('No WebGPU adapter available')
  const response = await fetch('./shaders.json')
  if (!response.ok) throw Error('Cannot fetch shader library (' + response.status + ')')
  const shaders = await response.json()
  const limits = adapter.limits
  const requiredLimits = {}
  for (const name of [
    'maxComputeInvocationsPerWorkgroup',
    'maxStorageBuffersPerShaderStage',
    'maxSampledTexturesPerShaderStage',
    'maxStorageBufferBindingSize',
    'maxBufferSize',
  ])
    requiredLimits[name] = limits[name]
  const device = await adapter.requestDevice({
    requiredLimits,
    requiredFeatures: ['float32-filterable'].filter((f) => adapter.features.has(f)),
  })
  const platform = new Platform(canvas, device, shaders)
  device.addEventListener('uncapturederror', (event) => error(event.error), {
    signal: platform.events.signal,
  })
  device.lost.then((info) => {
    if (!platform.closed) error(Error(info.message))
  })
  const done = (async () => {
    try {
      platform.module = await createApplication({ platform, printErr: console.error, onAbort: error })
      await platform.storage.restore(platform.module.FS)
      if (platform.closed) return
      status.textContent = ''
      await platform.module.callMain()
      if (!platform.frames && !platform.closed) throw Error('Application exited before presenting a frame')
    } catch (e) {
      error(e)
    } finally {
      await platform.dispose()
    }
  })()
  session = { platform, done }
  return platform
}
// Serialize overlapping reloads, including requests made during startup.
let transition = Promise.resolve()
function reload() {
  transition = transition.then(load, load)
  return transition
}
window.azora = {
  reload,
  get current() {
    return session?.platform
  },
}
window.addEventListener('pagehide', () => session?.platform.stop())
reload().catch(error)

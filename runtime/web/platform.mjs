import { Graphics } from './gpu.mjs'
import { Storage } from './storage.mjs'

const keys = new Map(
  Object.entries({
    Backspace: 8,
    Tab: 9,
    Enter: 13,
    NumpadEnter: 13,
    Escape: 27,
    Space: 32,
    ArrowLeft: 1001,
    ArrowRight: 1002,
    ArrowUp: 1003,
    ArrowDown: 1004,
    ShiftLeft: 1005,
    ShiftRight: 1005,
    ControlLeft: 1006,
    ControlRight: 1006,
    AltLeft: 1007,
    AltRight: 1007,
    MetaLeft: 1008,
    MetaRight: 1008,
    CapsLock: 1009,
    Insert: 1010,
    Delete: 1011,
    Home: 1012,
    End: 1013,
    PageUp: 1014,
    PageDown: 1015,
  }),
)
for (let i = 1; i <= 12; i++) keys.set('F' + i, 1020 + i)
for (let i = 48; i <= 57; i++) keys.set('Digit' + String.fromCharCode(i), i)
for (let i = 65; i <= 90; i++) keys.set('Key' + String.fromCharCode(i), i)
const utf8 = new TextEncoder()
const pointIn = (p, x, y, w, h) => p.x >= x && p.y >= y && p.x < x + w && p.y < y + h

export class Platform extends Graphics {
  storage = new Storage()
  webCommitFile(temporary, path) {
    return this.storage.commit(temporary, path)
  }
  webRemoveFile(path) {
    return this.storage.remove(path)
  }

  events = new AbortController()
  input = new Uint8Array(4656)
  touches = new Map()
  pointer = [0, 0]
  wheel = [0, 0]
  text = ''
  closed = false
  pending = []

  vkClock() {
    return performance.now() / 1000
  }
  vkEnterWorkingDirectory() {
    this.module.FS.chdir('/')
  }
  vkWindowOpen(title, width, height) {
    document.title = title
    const canvas = this.canvas
    canvas.width = width
    canvas.height = height
    canvas.style.aspectRatio = width + '/' + height
    this.context.configure({
      device: this.device,
      format: 'bgra8unorm',
      alphaMode: 'opaque',
      usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_DST,
    })
    const options = { signal: this.events.signal }
    const listen = (where, name, fn) => where.addEventListener(name, fn, options)
    const keyboard = (e) => {
      if (e.metaKey || (e.ctrlKey && e.code !== 'ControlLeft' && e.code !== 'ControlRight')) return
      const k = keys.get(e.code)
      if (!k) return
      e.preventDefault()
      const down = e.type === 'keydown'
      this.input[k] = Number(down)
      if (down) {
        this.input[2048 + k] |= e.repeat ? 2 : 1
        if (e.key.length === 1) this.text += e.key
        this.resumeAudio()
      }
    }
    listen(window, 'keydown', keyboard)
    listen(window, 'keyup', keyboard)
    listen(window, 'blur', () => {
      this.input.fill(0)
      this.touches.clear()
    })
    const pointer = (e) => {
      const r = canvas.getBoundingClientRect()
      const x = ((e.clientX - r.left) * width) / r.width,
        y = ((e.clientY - r.top) * height) / r.height
      this.pointer = [x, y]
      const b = [0, 2, 1][e.button],
        down = e.type === 'pointerdown'
      const up = e.type === 'pointerup' || e.type === 'pointercancel'
      if (down) {
        canvas.setPointerCapture(e.pointerId)
        this.resumeAudio()
      }
      if (e.pointerType === 'touch') {
        if (up) this.touches.delete(e.pointerId)
        else {
          const old = this.touches.get(e.pointerId)
          this.touches.set(e.pointerId, { x, y, start: old?.start ?? x, edge: down || !!old?.edge })
        }
      }
      if (b !== undefined && (up || down)) {
        this.input[4096 + b] = Number(down)
        if (down) this.input[4100 + b] = 1
      }
    }
    for (const type of ['pointermove', 'pointerdown', 'pointerup', 'pointercancel'])
      listen(canvas, type, pointer)
    listen(canvas, 'contextmenu', (e) => e.preventDefault())
    listen(canvas, 'wheel', (e) => {
      e.preventDefault()
      this.wheel[0] += e.deltaX
      this.wheel[1] -= e.deltaY
      this.input[4648] = Number(e.deltaMode === 0)
    })
    return this.keep(canvas)
  }
  vkWindowSize(i) {
    return i ? this.canvas.height : this.canvas.width
  }
  vkMouse(i) {
    return this.pointer[i]
  }
  vkMobilePerformance() {
    return Number(matchMedia('(pointer:coarse)').matches)
  }
  vkHasTouch() {
    return Number(navigator.maxTouchPoints > 0)
  }
  vkTouchIn(x, y, w, h, edge) {
    return Number([...this.touches.values()].some((t) => pointIn(t, x, y, w, h) && (!edge || t.pressed)))
  }
  vkTouchAxisX(x, y, w, h, travel) {
    const t = [...this.touches.values()].find((t) => pointIn(t, x, y, w, h))
    return t && travel > 0 ? Math.max(-1, Math.min(1, (t.x - t.start) / travel)) : 0
  }
  vkController(index, button) {
    const pad = navigator.getGamepads?.()[index]
    if (button < 0) return Number(!!pad?.connected)
    if (button >= 20) return (pad?.axes[button - 20] || 0) * (button % 2 ? -1 : 1)
    return pad?.buttons[button]?.value || 0
  }
  vkFullscreen() {
    const change = document.fullscreenElement ? document.exitFullscreen() : this.canvas.requestFullscreen()
    change.catch((e) => console.warn('Fullscreen requires a user gesture', e))
  }
  async vkClipboard() {
    const text = await navigator.clipboard.readText()
    if (this.clipboard) this.module._free(this.clipboard)
    const bytes = utf8.encode(text + '\0')
    this.clipboard = this.module._malloc(BigInt(bytes.length))
    this.module.HEAPU8.set(bytes, Number(this.clipboard))
    return this.clipboard
  }
  vkCopyText(text) {
    navigator.clipboard.writeText(text).catch(console.error)
  }
  async vkPoll(state) {
    if (this.closed) return 0
    // At most two submitted frames may be on their way to the display.
    if (this.pending.length >= 2) await this.pending.shift()
    if (this.closed) return 0
    await new Promise((resolve) => {
      this.wake = resolve
      this.request = requestAnimationFrame(resolve)
    })
    this.wake = null
    if (this.closed) return 0
    this.collect()
    const block = new DataView(this.input.buffer)
    block.setFloat64(4104, this.wheel[0], true)
    block.setFloat64(4112, this.wheel[1], true)
    const { written } = utf8.encodeInto(this.text, this.input.subarray(4128, 4639))
    block.setBigInt64(4120, BigInt(written), true)
    this.input[4128 + written] = 0
    this.module.HEAPU8.set(this.input, state)
    this.input.fill(0, 2048, 4096)
    this.input.fill(0, 4100, 4103)
    this.text = ''
    this.wheel = [0, 0]
    for (const t of this.touches.values()) {
      t.pressed = t.edge
      t.edge = false
    }
    return 1
  }
  vkPresentFrame(h, path) {
    if (path) throw Error('Native framebuffer capture is unavailable on Web')
    const texture = this.context.getCurrentTexture()
    this.get(h).encoder.copyTextureToTexture({ texture: this.get(this.surface).texture }, { texture }, [
      texture.width,
      texture.height,
    ])
    this.gfxCommit(h)
    this.pending.push(this.get(h).done)
    this.frames++
    return 1
  }
  vkWindowClose() {
    this.stop()
  }
  stop() {
    this.closed = true
    this.events.abort()
    cancelAnimationFrame(this.request)
    this.wake?.()
  }
  async dispose() {
    this.stop()
    this.storage.close()
    if (this.clipboard) this.module._free(this.clipboard)
    if (this.audio && this.audio.state !== 'closed') await this.audio.close()
    await this.device.queue.onSubmittedWorkDone()
    this.pending.length = 0
    this.disposeGraphics()
    this.module = null
  }

  makeTextLine(text, size, ptr, font) {
    const ctx = new OffscreenCanvas(1, 1).getContext('2d')
    const family = font.toLowerCase().includes('mono') ? 'monospace' : 'system-ui'
    const style = font.toLowerCase().includes('bold') ? 'bold' : 'normal'
    ctx.font = style + ' ' + size + 'px ' + family
    const metrics = ctx.measureText(text)
    const values = [metrics.width, metrics.fontBoundingBoxAscent, metrics.fontBoundingBoxDescent]
    const memory = new DataView(this.module.HEAPU8.buffer)
    values.forEach((value, i) => memory.setFloat64(ptr + 3840 + i * 8, value, true))
    return this.keep({ text, font: ctx.font, metrics })
  }
  dropLine(id) {
    this.gfxRelease(id)
  }
  inkCenter(id, scratch, mid) {
    const m = this.get(id).metrics
    return mid - m.fontBoundingBoxAscent + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2
  }
  textBitmap(line, width, height, scale, descent) {
    if (width <= 0 || height <= 0) return 0
    const { text, font, metrics } = this.get(line)
    const ctx = new OffscreenCanvas(width, height).getContext('2d')
    ctx.scale(scale, scale)
    ctx.font = font
    ctx.fillStyle = 'white'
    ctx.fillText(text, 0, metrics.fontBoundingBoxAscent)
    const bytes = ctx.getImageData(0, 0, width, height).data
    const ptr = Number(this.module._malloc(BigInt(bytes.length)))
    this.module.HEAPU8.set(bytes, ptr)
    return ptr
  }

  resumeAudio() {
    if (this.audio?.state === 'suspended') this.audio.resume().catch(console.warn)
  }
  async clipLoad(ptr, length) {
    this.audio ??= new AudioContext()
    const encoded = this.module.HEAPU8.slice(ptr, ptr + length).buffer
    try {
      const buffer = await this.audio.decodeAudioData(encoded)
      const gain = this.audio.createGain()
      gain.connect(this.audio.destination)
      return this.keep({ buffer, gain, rate: 1, loops: 0, offset: 0, source: null })
    } catch (e) {
      console.error('Cannot decode audio clip', e)
      return 0
    }
  }
  clipLoop(id, count) {
    this.get(id).loops = count
  }
  clipVolume(id, value) {
    this.get(id).gain.gain.value = value
  }
  clipRate(id, value) {
    const clip = this.get(id)
    if (clip.source) {
      const now = this.audio.currentTime
      clip.offset += (now - clip.started) * clip.rate
      clip.started = now
      clip.source.playbackRate.value = value > 0 ? value : 1
    }
    clip.rate = value > 0 ? value : 1
  }
  clipPlay(id) {
    const clip = this.get(id)
    if (clip.source) return
    const source = this.audio.createBufferSource()
    clip.source = source
    source.buffer = clip.buffer
    source.connect(clip.gain)
    source.playbackRate.value = clip.rate
    source.loop = clip.loops !== 0
    source.onended = () => {
      source.disconnect()
      if (clip.source === source) {
        clip.source = null
        clip.offset = 0
      }
    }
    clip.started = this.audio.currentTime
    if (clip.loops < 0) source.start(clip.started, clip.offset)
    else source.start(clip.started, clip.offset, clip.buffer.duration * (1 + clip.loops) - clip.offset)
  }
  clipStop(id) {
    const clip = this.get(id)
    if (!clip.source) return
    const position = clip.offset + (this.audio.currentTime - clip.started) * clip.rate
    clip.offset = position % clip.buffer.duration
    if (clip.loops > 0) clip.loops = Math.max(0, clip.loops - Math.floor(position / clip.buffer.duration))
    clip.source.stop()
    clip.source = null
  }
  clipRewind(id) {
    this.clipStop(id)
    this.get(id).offset = 0
  }
  clipPlaying(id) {
    return Number(!!this.get(id).source)
  }
  clipRelease(id) {
    this.clipStop(id)
    this.get(id).gain.disconnect()
    this.gfxRelease(id)
  }
  openStream(rate, ptr) {
    this.audio ??= new AudioContext()
    const stream = { rate, at: this.audio.currentTime, origin: this.audio.currentTime, sources: new Set() }
    const id = this.keep(stream)
    const mem = new DataView(this.module.HEAPU8.buffer)
    mem.setBigInt64(ptr, BigInt(id), true)
    mem.setBigInt64(ptr + 8, BigInt(rate), true)
    return id
  }
  streamReady() {
    return Number(this.audio.state === 'running')
  }
  streamPosition(id) {
    const s = this.get(id)
    return Math.floor((this.audio.currentTime - s.origin) * s.rate)
  }
  queueStream(id, rate, ptr, count) {
    const stream = this.get(id)
    const samples = new Float64Array(this.module.HEAPU8.buffer, ptr, count * 2)
    const buffer = this.audio.createBuffer(2, count, rate)
    for (let i = 0; i < 2; i++) {
      const out = buffer.getChannelData(i)
      for (let j = 0; j < count; j++) out[j] = samples[j * 2 + i]
    }
    const source = this.audio.createBufferSource()
    source.buffer = buffer
    source.connect(this.audio.destination)
    source.onended = () => {
      source.disconnect()
      stream.sources.delete(source)
    }
    stream.sources.add(source)
    stream.at = Math.max(this.audio.currentTime, stream.at)
    source.start(stream.at)
    stream.at += buffer.duration
  }
  closeStream(id) {
    for (const source of this.get(id).sources) source.stop()
    this.gfxRelease(id)
  }
}

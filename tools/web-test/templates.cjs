// Run after the Web exports have been built. The browser receives real pointer
// and keyboard events. Observe the renderer's input without changing the game.
const { chromium } = require('playwright-core')
const assert = require('node:assert/strict')
const http = require('node:http')
const persistence = require('./persistence.cjs')
const fs = require('node:fs')
const path = require('node:path')
const root = path.resolve(__dirname, '../..')
const output = path.join(root, 'build/web-results')
const templates = fs
  .readdirSync(path.join(root, 'templates'))
  .filter((n) => fs.existsSync(path.join(root, 'templates', n, 'src')))
const server = http.createServer((req, res) => {
  const [, name, requested] = req.url.split('/')
  const file = requested || 'index.html'
  if (!templates.includes(name) || !/^[-\w.]+$/.test(file) || file.includes('..')) {
    res.writeHead(400).end()
    return
  }
  const src = path.join(root, 'templates', name, '.azora-build/web/site', file)
  if (!fs.existsSync(src)) {
    res.writeHead(404).end()
    return
  }
  res.setHeader(
    'content-type',
    {
      '.mjs': 'text/javascript',
      '.wasm': 'application/wasm',
      '.json': 'application/json',
      '.html': 'text/html',
    }[path.extname(file)] || 'application/octet-stream',
  )
  fs.createReadStream(src).pipe(res)
})

async function observe(page) {
  await page.evaluate(() => {
    const p = window.azora.current
    const state = (window.observed = { texts: [], models: [], view: null, camera: null })
    const line = p.makeTextLine.bind(p)
    p.makeTextLine = (text, ...args) => {
      state.texts.push(text)
      return line(text, ...args)
    }
    const bytes = p.gfxSetVertexBytes.bind(p)
    let meshes = []
    p.gfxSetVertexBytes = (enc, ptr, length, index) => {
      const shader = p.get(enc).renderPipelineState?.stages[0]?.name
      const floats = new Float32Array(p.module.HEAPU8.buffer, ptr, length / 4)
      if (shader === 'resolveVertex') state.camera = Array.from(floats.slice(0, 16))
      if (shader === 'sceneVertex' && index === 1) {
        state.view = Array.from(floats.slice(0, 16))
        meshes.push(Array.from(floats.slice(16, 32)))
      }
      return bytes(enc, ptr, length, index)
    }
    const present = p.vkPresentFrame.bind(p)
    p.vkPresentFrame = (...args) => {
      state.models = meshes
      meshes = []
      return present(...args)
    }
  })
}
async function advance(page, n = 4) {
  const start = await page.evaluate(() => window.azora.current.frames)
  await page.waitForFunction(
    (count) => window.azora.current.frames >= count || window.azora.current.closed,
    start + n,
  )
  assert.equal(await page.evaluate(() => window.azora.current.closed), false, 'unexpected exit')
}
async function pressKey(page, key, frames = 4) {
  await page.keyboard.down(key)
  await advance(page, frames)
  await page.keyboard.up(key)
  await advance(page, 2)
}
async function input(page, name) {
  const press = (key, frames) => pressKey(page, key, frames)
  const read = () => page.evaluate(() => window.observed)
  const text = async (pattern) => assert.match((await read()).texts.join(' | '), pattern)
  const click = async (x, y) => {
    const box = await page.locator('canvas').boundingBox()
    await page.mouse.move(box.x + x * box.width, box.y + y * box.height)
    await page.mouse.down()
    await advance(page, 3)
    await page.mouse.up()
    await advance(page)
  }
  await observe(page)
  await advance(page)
  const before = await read()
  switch (name) {
    case 'app':
      await click(0.5, 0.49)
      await text(/Hello from .*\(1\)/)
      return 'Greeting button'
    case 'ui-compose':
      await click(0.75, 0.043)
      await text(/rows: 7/)
      return 'Added a row'
    case 'game-shapes':
      await press('Space')
      await text(/Resume spin/)
      return 'Paused spin'
    case 'game-ecs': {
      await press('Space')
      const frozen = (await read()).models
      assert.ok(frozen.length > 1)
      await advance(page)
      assert.deepEqual((await read()).models, frozen)
      await press('Space')
      assert.notDeepEqual((await read()).models, frozen)
      return 'Cube transforms pause and resume'
    }
    case 'blank-3d':
    case 'third-person':
    case 'game': {
      const field = name === 'game' ? 'view' : 'camera'
      assert.equal(before[field]?.length, 16, 'no camera transform')
      await press('w', 10)
      assert.notDeepEqual((await read())[field], before[field])
      return 'Camera moved'
    }
    case 'game-runner':
      await press('ArrowRight')
      assert.ok((await read()).models.some((m) => m[12] > 0 && m[14] === 0 && m[13] === 0.5))
      return 'Changed lanes'
    case 'game-tetris':
      await press('Space')
      await text(/Score [1-9]/)
      return 'Hard drop increased score'
    case 'game-sidescroller-2d':
      await press('d', 10)
      await text(/Distance [1-9]/)
      return 'Distance increased'
    case 'game-racing':
      await press('w', 12)
      await text(/Speed [1-9]/)
      return 'Accelerated'
    case 'game-sidescroller-3d':
      await press('Enter')
      await text(/HEALTH/)
      return 'Entered play'
    case 'adventure':
      await press('F5')
      await text(/Saved/)
      await press('F9')
      await text(/Loaded/)
      return 'Saved and loaded'
    case 'dolomites-drive':
      await press('w', 25)
      await text(/ [1-9]\d* km\/h/)
      await press('Escape')
      await text(/Paused/)
      await press('Escape')
      return 'Accelerated, paused and resumed'
    default:
      throw Error('Missing interaction check for ' + name)
  }
}

async function verify(page, name) {
  const errors = []
  page.setDefaultTimeout(45000)
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(m.text())
  })
  await page.goto('http://127.0.0.1:' + server.address().port + '/' + name + '/')
  await page.waitForFunction(
    () =>
      window.azora?.current?.frames >= 4 ||
      (document.querySelector('output').textContent &&
        document.querySelector('output').textContent !== 'Loading…'),
  )
  assert.equal(await page.locator('output').textContent(), '')
  const visible = await page.evaluate(async () => {
    const p = window.azora.current
    const texture = p.get(p.surface).texture
    const { width, height } = texture
    const stride = Math.ceil(width / 64) * 256
    const read = p.device.createBuffer({
      size: height * stride,
      usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ,
    })
    try {
      const enc = p.device.createCommandEncoder()
      enc.copyTextureToBuffer({ texture }, { buffer: read, bytesPerRow: stride }, [width, height])
      p.device.queue.submit([enc.finish()])
      await read.mapAsync(GPUMapMode.READ)
      const pixels = new Uint32Array(read.getMappedRange())
      const colors = new Set()
      for (let y = 0; y < height; y += 2)
        for (let x = 0; x < width; x += 2) colors.add(pixels[(y * stride) / 4 + x])
      return { colors: colors.size, draws: p.draws }
    } finally {
      read.destroy()
    }
  })
  assert.ok(visible.draws > 0)
  // The unedited blank scene contains zero entities. Its observable state
  // is the view matrix submitted to the resolve pass.
  if (name !== 'blank-3d') assert.ok(visible.colors > 2, 'empty render target')
  await page.screenshot({ path: path.join(output, name + '.png') })
  const action = await input(page, name)
  if (['game-racing', 'game-sidescroller-3d'].includes(name))
    assert.equal(await page.evaluate(() => window.azora.current.audio.state), 'running')
  await page.screenshot({ path: path.join(output, name + '-input.png') })
  const shaders = await page.evaluate(async () => {
    const platform = window.azora.current
    for (const [key, shader] of Object.entries(platform.shaders)) {
      const info = await platform.compileShader(key, shader).getCompilationInfo()
      for (const m of info.messages)
        if (m.type === 'error') throw Error(key + ' ' + m.lineNum + ' ' + m.message)
    }
    return Object.keys(platform.shaders).length
  })
  const counts = []
  for (let n = 0; n < 2; n++) {
    const released = await page.evaluate(async () => {
      const old = window.azora.current
      await window.azora.reload()
      return (
        old.closed &&
        !old.storage.db &&
        !old.storage.fs &&
        !old.module &&
        !old.resources.size &&
        !old.pages.length &&
        !old.retired.length &&
        old.events.signal.aborted &&
        (!old.audio || old.audio.state === 'closed') &&
        (await old.device.lost).reason === 'destroyed'
      )
    })
    assert.ok(released, 'old session still owns resources')
    await advance(page, 5)
    counts.push(await page.evaluate(() => window.azora.current.draws))
    assert.ok(counts[n] > 0, 'no draw after reload')
  }
  assert.deepEqual(errors, [])
  return { name, ...visible, action, shaders, afterReload: counts }
}

;(async () => {
  fs.mkdirSync(output, { recursive: true })
  const options = {
    executablePath: process.env.CHROME,
    channel: process.env.CHROME ? undefined : 'chrome',
    headless: true,
  }
  const browser = await chromium.launch(options)
  const results = []
  try {
    await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve))
    const selected = process.argv.slice(2)
    assert.ok(templates.length, 'No template projects found')
    for (const name of selected.length ? selected : templates) {
      assert.ok(templates.includes(name), 'Unknown template ' + name)
      assert.ok(
        fs.existsSync(path.join(root, 'templates', name, '.azora-build/web/site/index.html')),
        'Build the Web export first for ' + name,
      )
      const page = await browser.newPage({ viewport: { width: 1280, height: 800 } })
      try {
        const result = await verify(page, name)
        results.push(result)
        console.log('PASS', JSON.stringify(result))
      } catch (e) {
        console.error('FAIL', name, e.stack.slice(0, 760))
        process.exitCode = 1
      } finally {
        await page.close()
      }
    }
    let saves
    if (results.some((r) => r.name === 'adventure')) {
      const origin = 'http://127.0.0.1:' + server.address().port
      saves = await persistence(origin, options, observe, pressKey, results.some((r) => r.name === 'app'))
      console.log('PASS persistence', JSON.stringify(saves))
    }
    fs.writeFileSync(
      path.join(output, 'results.json'),
      JSON.stringify({ browser: browser.version(), results, saves }, null, 2),
    )
  } finally {
    server.close()
    await browser.close()
  }
})()

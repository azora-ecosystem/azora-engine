const { chromium } = require('playwright-core')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')

module.exports = async function persistence(origin, options, observe, press, checkIsolation) {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'azora-web-'))
  const errors = []
  const save = '/Saves/run.azon'
  const binary = '/profiles/încercare/slot 2.bin'
  let context, page
  const report = {}

  async function launch() {
    context = await chromium.launchPersistentContext(profile, options)
    page = context.pages()[0]
    page.on('pageerror', (e) => errors.push(e.message))
    page.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text())
    })
    await page.goto(origin + '/adventure/')
    await ready()
  }
  async function ready() {
    await page.waitForFunction(() => window.azora?.current?.frames >= 4)
    await observe(page)
  }
  const bytes = (file) =>
    page.evaluate((name) => Array.from(window.azora.current.module.FS.readFile(name)), file)
  async function action(key, expected) {
    await page.evaluate(() => (window.observed.texts.length = 0))
    await press(page, key)
    assert.ok(await page.evaluate((text) => window.observed.texts.includes(text), expected), expected)
  }
  const write = (file, bytes) =>
    page.evaluate(
      async ({ file, bytes }) => {
        const p = window.azora.current
        const fs = p.module.FS
        fs.mkdirTree(file.slice(0, file.lastIndexOf('/')))
        fs.writeFile(file + '.tmp', new Uint8Array(bytes))
        return p.webCommitFile(file + '.tmp', file)
      },
      { file, bytes },
    )

  try {
    await launch()
    await action('F9', 'Nothing is saved yet')
    await action('F5', 'Saved')
    const first = await bytes(save)
    assert.ok(first.length)
    await page.evaluate(async () => {
      await window.azora.reload()
    })
    await ready()
    assert.deepEqual(await bytes(save), first)
    await action('F9', 'Loaded')
    report.runtimeReloadBytes = first.length

    await press(page, 'w', 15)
    await action('F5', 'Saved')
    const second = await bytes(save)
    assert.notDeepEqual(first, second)
    await page.reload()
    await ready()
    assert.deepEqual(await bytes(save), second)
    assert.deepEqual(await bytes(save + '.previous'), first)
    await action('F9', 'Loaded')

    report.pageReloadBytes = second.length
    const data = [0, 1, 128, 255, 0]
    assert.equal(await write(binary, data), 1)
    // Closing a persistent context also exits its browser process.
    await context.close()
    await launch()
    const restored = await bytes(save)
    assert.deepEqual(restored, second)
    report.browserRestartBytes = restored.length
    const restoredBinary = await bytes(binary)
    assert.deepEqual(restoredBinary, data)
    report.binaryBytes = restoredBinary.length
    await action('F9', 'Loaded')
    const exists = (file) =>
      page.evaluate((name) => window.azora.current.module.FS.analyzePath(name).exists, file)
    if (checkIsolation) {
      await page.goto(origin + '/app/')
      await ready()
      report.isolated = !(await exists(binary))
      assert.ok(report.isolated)
      await page.goto(origin + '/adventure/')
      await ready()
    }
    // A real quota rejection must leave both the live file and disk copy intact.
    const cdp = await context.newCDPSession(page)
    await cdp.send('Storage.overrideQuotaForOrigin', { origin, quotaSize: 1024 * 1024 })
    try {
      const committed = await page.evaluate(async (file) => {
        const p = window.azora.current
        const fs = p.module.FS
        const block = new Uint8Array(4 * 1024 * 1024)
        for (let offset = 0; offset < block.length; offset += 65536)
          crypto.getRandomValues(block.subarray(offset, offset + 65536))
        fs.writeFile(file + '.tmp', block)
        return p.webCommitFile(file + '.tmp', file)
      }, binary)
      report.quotaRejected = committed === 0
      assert.ok(report.quotaRejected)
      assert.deepEqual(await bytes(binary), data)
    } finally {
      await cdp.send('Storage.overrideQuotaForOrigin', { origin })
      await cdp.detach()
    }
    await page.reload()
    await ready()
    assert.deepEqual(await bytes(binary), data)
    // Damage the current file, leaving the engine's actual backup in place.
    assert.equal(await write(save, [1, 2, 3]), 1)
    assert.equal(await page.evaluate((file) => window.azora.current.webRemoveFile(file), binary), 1)
    await page.reload()
    await ready()
    assert.deepEqual(await bytes(save), [1, 2, 3])
    const backup = await bytes(save + '.previous')
    assert.deepEqual(backup, first)
    await action('F9', 'Loaded')
    report.backupBytes = backup.length
    report.deleted = !(await exists(binary))
    assert.ok(report.deleted)
    assert.deepEqual(errors, [])
    return report
  } finally {
    await context?.close()
    fs.rmSync(profile, { recursive: true, force: true })
  }
}

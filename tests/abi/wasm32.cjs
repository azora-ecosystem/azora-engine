// Buffers belong to the C instance. The Azora instance exchanges only
// numerical handles and scalars through the compiler-generated host.
const fs = require('node:fs')
const path = require('node:path')
const dir = path.join(__dirname, '.azora-build')
const program = new WebAssembly.Module(fs.readFileSync(path.join(dir, 'probe.wasm')))
const names = WebAssembly.Module.imports(program)
  .map(({ name }) => name)
  .filter((name) => /^(abi|az_)/.test(name))

if (process.argv[2] === '--exports') {
  console.log(names.map((name) => '_' + name).join(','))
} else {
  const createRuntime = require(path.join(dir, 'runtime.cjs'))
  const createHost = eval(fs.readFileSync(path.join(dir, 'probe.host.js'), 'utf8'))
  createRuntime().then((runtime) => {
    const services = {}
    for (const name of names) {
      services[name] = runtime['_' + name]
      if (typeof services[name] !== 'function') throw Error('Missing C export ' + name)
    }
    const host = createHost((text) => process.stdout.write(text), services)
    const instance = new WebAssembly.Instance(program, host.imports)
    host.attach(instance)
    instance.exports.main()
  })
}

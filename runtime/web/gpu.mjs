// Device ABI shared with engine.objc.device. Handles are session-local and
// independent of Wasm addresses. Byte bindings must survive scratch reuse.
const formats = new Map([
  [10, 'r8unorm'],
  [25, 'r16float'],
  [30, 'rg8unorm'],
  [70, 'rgba8unorm'],
  [80, 'bgra8unorm'],
  [115, 'rgba16float'],
  [125, 'rgba32float'],
  [252, 'depth32float'],
])
const compares = ['never', 'less', 'equal', 'less-equal', 'greater', 'not-equal', 'greater-equal', 'always']
const factors = { 0: 'zero', 1: 'one', 4: 'src-alpha', 5: 'one-minus-src-alpha' }
const topology = ['point-list', 'line-list', 'line-strip', 'triangle-list', 'triangle-strip']
const align = (n, a) => Math.ceil(n / a) * a
const slots = () => ({ buffers: [], textures: [], samplers: [] })

export class Graphics {
  constructor(canvas, device, shaders) {
    this.canvas = canvas
    this.device = device
    this.context = canvas.getContext('webgpu')
    this.shaders = shaders
    this.resources = new Map()
    this.transient = new Set()
    this.retired = []
    this.samplers = new Map()
    this.pages = []
    this.nextHandle = 1
    this.frames = 0
    this.draws = 0
    this.installSetters()
  }

  keep(value, temporary = false) {
    const id = this.nextHandle++
    this.resources.set(id, value)
    if (temporary) this.transient.add(id)
    return id
  }
  get(id) {
    if (!id) return null
    const obj = this.resources.get(id)
    if (!obj) throw Error('Invalid or already released GPU handle ' + id)
    return obj
  }
  gfxRelease(id) {
    if (!id || !this.resources.has(id)) return
    const item = this.get(id)
    this.resources.delete(id)
    this.transient.delete(id)
    if (item.attachments) for (const child of item.attachments) this.gfxRelease(child)
    if (item.address) this.module._free(BigInt(item.address))
    // Destroy only after all references in the current submission have been consumed.
    if (item.owned) this.retired.push(item.owned)
  }
  gfxAutorelease(id) {
    this.transient.add(id)
    return id
  }
  collect() {
    for (const id of this.transient) this.gfxRelease(id)
    for (const resource of this.retired) resource.destroy()
    this.retired.length = 0
    for (const page of this.pages) page.used = 0
  }
  disposeGraphics() {
    for (const id of this.resources.keys()) this.gfxRelease(id)
    this.collect()
    for (const p of this.pages) p.buffer.destroy()
    this.pages.length = 0
    this.samplers.clear()
    this.context.unconfigure()
    this.mipPipelines?.clear()
    this.volumePipelines?.clear()
    this.white = null
    this.shaders = null
    this.device.destroy()
  }

  gfxDevice() {
    return this.keep(this.device)
  }
  gfxLayer() {
    return this.keep(this.context)
  }
  gfxNewCommandQueue() {
    return this.keep(this.device.queue)
  }
  vkAcquire() {
    // A JSPI wait may yield to the compositor in the middle of a frame.
    // Keep an owned surface until presentation, when the swapchain is current.
    if (!this.surface) {
      const desc = this.gfxTexture2D(80, this.canvas.width, this.canvas.height, 0)
      this.gfxSetUsage(desc, 5)
      this.surface = this.gfxCreateTexture(0, desc)
    }
    return this.surface
  }
  gfxWidth(id) {
    return this.get(id)?.texture.width || 0
  }
  gfxHeight(id) {
    return this.get(id)?.texture.height || 0
  }
  gfxPixelFormat(id) {
    return this.get(id)?.pixelFormat || 0
  }
  gfxTextureDescriptor() {
    return this.keep({})
  }
  gfxDepthStencilDescriptor() {
    return this.keep({})
  }
  gfxSamplerDescriptor() {
    return this.keep({})
  }
  gfxDepthState(_, desc) {
    return this.keep({ ...this.get(desc) })
  }
  gfxSamplerState(_, desc) {
    return this.keep({ ...this.get(desc) })
  }
  gfxTexture2D(pixelFormat, width, height, mip) {
    const mipmapLevelCount = mip ? Math.floor(Math.log2(Math.max(width, height))) + 1 : 1
    return this.keep({ pixelFormat, width, height, mipmapLevelCount }, true)
  }
  layerTexture(device, size, layers) {
    const id = this.gfxTexture2D(70, size, size, 1)
    this.get(id).layers = layers
    return this.gfxCreateTexture(device, id)
  }
  gfxCreateTexture(_, desc) {
    const d = this.get(desc)
    // WebGPU core has no rg8 or r16 storage textures. Preserve the
    // requested channels and precision in a writable four-channel view.
    const format =
      (d.usage & 2 && { 30: 'rgba8unorm', 25: 'rgba16float' }[d.pixelFormat]) || formats.get(d.pixelFormat)
    if (!format) throw Error('Unsupported texture format ' + d.pixelFormat)
    const dimension = d.textureType === 7 ? '3d' : '2d'
    const mipLevelCount = d.mipmapLevelCount || 1
    const size = [d.width, d.height, d.layers || d.depth || 1]
    let usage = GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST | GPUTextureUsage.COPY_SRC
    if (d.usage & 2) usage |= GPUTextureUsage.STORAGE_BINDING
    if (d.usage & 4 || (dimension === '2d' && mipLevelCount > 1) || format === 'depth32float')
      usage |= GPUTextureUsage.RENDER_ATTACHMENT
    const texture = this.device.createTexture({ size, format, dimension, mipLevelCount, usage })
    return this.keep({
      texture,
      owned: texture,
      pixelFormat: d.pixelFormat,
      view: texture.createView(d.layers ? { dimension: '2d-array' } : {}),
    })
  }
  gfxUploadRegion(id, x, y, z, w, h, depth, mip, ptr, pitch) {
    const { texture } = this.get(id)
    this.device.queue.writeTexture(
      { texture, origin: [x, y, z], mipLevel: mip },
      this.module.HEAPU8,
      { offset: ptr, bytesPerRow: pitch, rowsPerImage: h },
      [w, h, depth],
    )
  }
  copyLayers(encoder, src, from, dst, to, count, levels) {
    const commands = this.get(encoder).cmd.encoder
    const a = this.get(src).texture,
      b = this.get(dst).texture
    for (let i = 0; i < levels; i++)
      commands.copyTextureToTexture(
        { texture: a, mipLevel: i, origin: [0, 0, from] },
        { texture: b, mipLevel: i, origin: [0, 0, to] },
        [Math.max(1, a.width >> i), Math.max(1, a.height >> i), count],
      )
  }
  gfxCopyTexture(h, a, b) {
    this.copyLayers(h, a, 0, b, 0, 1, 1)
  }
  gfxCreateBuffer(_, length) {
    if (!length) return 0
    const address = Number(this.module._malloc(BigInt(length)))
    if (!address) throw Error('Could not allocate ' + length + ' bytes for buffer')
    const usage =
      GPUBufferUsage.STORAGE | GPUBufferUsage.INDEX | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC
    const buffer = this.device.createBuffer({ size: align(length, 4), usage })
    return this.keep({ address, length, buffer, owned: buffer, dirty: true })
  }
  gfxContents(id) {
    const b = this.get(id)
    b.dirty = true
    return b.address
  }
  gfxUploadBuffer(device, ptr, length) {
    const h = this.gfxCreateBuffer(device, length)
    if (h) this.module.HEAPU8.copyWithin(this.get(h).address, ptr, ptr + length)
    return h
  }
  upload(b) {
    if (b.dirty) {
      this.device.queue.writeBuffer(b.buffer, 0, this.module.HEAPU8, b.address, align(b.length, 4))
      b.dirty = false
    }
    return b.buffer
  }
  gfxCopyBuffer(h, src, from, dst, to, size) {
    const a = this.get(src),
      b = this.get(dst)
    this.module.HEAPU8.copyWithin(b.address + to, a.address + from, a.address + from + size)
    this.get(h).cmd.encoder.copyBufferToBuffer(this.upload(a), from, this.upload(b), to, size)
  }
  gfxFillBuffer(h, id, offset, length, value) {
    const b = this.get(id)
    this.module.HEAPU8.fill(value, b.address + offset, b.address + offset + length)
    const buffer = this.upload(b)
    if (!value) this.get(h).cmd.encoder.clearBuffer(buffer, offset, length)
    else this.device.queue.writeBuffer(buffer, offset, this.module.HEAPU8, b.address + offset, length)
  }
  snapshot(ptr, length) {
    const size = align(length, 4),
      stride = align(length, 256)
    let page = this.pages.find((p) => p.used + stride <= p.buffer.size)
    if (!page) {
      const usage = GPUBufferUsage.UNIFORM | GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST
      const buffer = this.device.createBuffer({ size: Math.max(1 << 20, stride), usage })
      page = { buffer, used: 0 }
      this.pages.push(page)
    }
    const offset = page.used
    page.used += stride
    this.device.queue.writeBuffer(page.buffer, offset, this.module.HEAPU8, ptr, size)
    return { buffer: page.buffer, offset, size }
  }

  loadShaderLibrary(_, path) {
    const prefix = path.replace(/^\.?\/?shaders\/spirv\//, '').replace(/\.spv\.stamp$/, '') + '.'
    if (!Object.keys(this.shaders).some((key) => key.startsWith(prefix)))
      throw Error('Missing shader library ' + path)
    return this.keep({ prefix })
  }
  gfxFunction(library, name) {
    const key = this.get(library).prefix + name
    const shader = this.shaders[key]
    if (!shader) throw Error('Missing shader ' + key)
    this.compileShader(key, shader)
    return this.keep(shader)
  }
  compileShader(key, shader) {
    if (shader.module) return shader.module
    const code = shader.code
      .replaceAll('texture_storage_2d<rg8unorm,', 'texture_storage_2d<rgba8unorm,')
      .replaceAll('texture_storage_2d<r16float,', 'texture_storage_2d<rgba16float,')
    shader.module = this.device.createShaderModule({ label: key, code })
    return shader.module
  }
  gfxRenderPipelineDescriptor() {
    return this.keep({ colors: [], attachments: [] })
  }
  gfxRenderPassDescriptor() {
    return this.gfxAutorelease(this.gfxRenderPipelineDescriptor())
  }
  attachment(d, obj) {
    if (!obj.id) {
      obj.id = this.keep(obj)
      d.attachments.push(obj.id)
    }
    return obj.id
  }
  gfxColor(h, i) {
    const d = this.get(h)
    return this.attachment(d, (d.colors[i] ??= {}))
  }
  gfxDepthAttachment(h) {
    const d = this.get(h)
    return this.attachment(d, (d.depth ??= {}))
  }
  gfxSetClearColor(h, ...values) {
    this.get(h).clearValue = values
  }
  gfxSetClearDepth(h, value) {
    this.get(h).clearValue = value
  }
  installSetters() {
    for (const key of [
      'Width',
      'Height',
      'Depth',
      'MipmapLevelCount',
      'PixelFormat',
      'StorageMode',
      'Usage',
      'TextureType',
      'MinFilter',
      'MagFilter',
      'DepthCompareFunction',
      'DepthWriteEnabled',
      'BlendingEnabled',
      'SourceRGBBlendFactor',
      'DestinationRGBBlendFactor',
      'SourceAlphaBlendFactor',
      'DestinationAlphaBlendFactor',
      'DepthAttachmentPixelFormat',
      'LoadAction',
      'StoreAction',
      'CullMode',
      'FrontFacingWinding',
      'VertexFunction',
      'FragmentFunction',
      'Texture',
      'RenderPipelineState',
      'DepthStencilState',
      'ComputePipelineState',
    ]) {
      const field = key[0].toLowerCase() + key.slice(1)
      const handle = /Function$|State$|^Texture$/.test(key) && key !== 'DepthCompareFunction'
      this['gfxSet' + key] = (id, value) => {
        this.get(id)[field] = handle ? this.get(value) : value
      }
    }
    for (const [prefix, index] of [
      ['Vertex', 0],
      ['Fragment', 1],
      ['', 0],
    ]) {
      this['gfxSet' + prefix + 'Buffer'] = (h, b, offset, slot) => {
        this.get(h).slots[index].buffers[slot] = b ? { ref: this.get(b), offset } : null
      }
      this['gfxSet' + prefix + 'Bytes'] = (h, p, n, slot) => {
        this.get(h).slots[index].buffers[slot] = this.snapshot(p, n)
      }
      this['gfxSet' + (prefix || 'Compute') + 'Texture'] = (h, t, slot) => {
        this.get(h).slots[index].textures[slot] = this.get(t)
      }
    }
  }
  gfxRenderPipeline(_, desc) {
    const d = this.get(desc)
    return this.keep({
      stages: [d.vertexFunction, d.fragmentFunction],
      colors: d.colors,
      variants: new Map(),
    })
  }
  gfxComputePipeline(_, f) {
    const shader = this.get(f)
    const pipeline = this.device.createComputePipeline({
      label: shader.name,
      layout: 'auto',
      compute: { module: shader.module, entryPoint: shader.name },
    })
    return this.keep({ stages: [shader], pipeline })
  }
  gfxCommandBuffer() {
    return this.keep({ encoder: this.device.createCommandEncoder(), start: performance.now() }, true)
  }
  gfxComputeCommandEncoder(h) {
    const cmd = this.get(h)
    return this.keep({ cmd, pass: cmd.encoder.beginComputePass(), slots: [slots()] }, true)
  }
  gfxBlitCommandEncoder(h) {
    return this.keep({ cmd: this.get(h) }, true)
  }
  gfxRenderEncoder(h, descriptor) {
    const cmd = this.get(h),
      d = this.get(descriptor)
    const colorAttachments = d.colors.map((c) => ({
      view: c.texture.view,
      loadOp: c.loadAction === 1 ? 'load' : 'clear',
      storeOp: c.storeAction === 1 ? 'store' : 'discard',
      clearValue: c.clearValue || [0, 0, 0, 0],
    }))
    const z = d.depth
    const depthStencilAttachment = z?.texture
      ? {
          view: z.texture.view,
          depthLoadOp: z.loadAction === 1 ? 'load' : 'clear',
          depthStoreOp: z.storeAction === 1 ? 'store' : 'discard',
          depthClearValue: z.clearValue ?? 1,
        }
      : undefined
    const pass = cmd.encoder.beginRenderPass({ colorAttachments, depthStencilAttachment })
    const target = d.colors[0]?.texture || z.texture
    return this.keep(
      {
        cmd,
        pass,
        slots: [slots(), slots()],
        target: target.texture,
        formats: d.colors.map((c) => c.texture.texture.format),
        depthFormat: z?.texture?.texture.format,
      },
      true,
    )
  }
  gfxEndEncoding(h) {
    this.get(h).pass?.end()
  }
  gfxCommit(h) {
    const cmd = this.get(h)
    this.device.queue.submit([cmd.encoder.finish()])
    cmd.done = this.device.queue.onSubmittedWorkDone().then(() => {
      cmd.end = performance.now()
    })
    return 1
  }
  async gfxWaitUntilCompleted(h) {
    await this.get(h).done
  }
  gfxStartTime(h) {
    return this.get(h).start / 1000
  }
  gfxEndTime(h) {
    return this.get(h).end / 1000
  }
  gfxSetScissorRect(h, x, y, w, height) {
    const e = this.get(h)
    const left = Math.max(0, Math.min(x, e.target.width)),
      top = Math.max(0, Math.min(y, e.target.height))
    e.pass.setScissorRect(
      left,
      top,
      Math.max(0, Math.min(x + w, e.target.width) - left),
      Math.max(0, Math.min(y + height, e.target.height) - top),
    )
  }
  sampler(flags) {
    if (!this.samplers.has(flags)) {
      const mode = flags & 2 ? 'repeat' : 'clamp-to-edge',
        filter = flags & 1 ? 'nearest' : 'linear'
      this.samplers.set(
        flags,
        this.device.createSampler({
          addressModeU: mode,
          addressModeV: mode,
          addressModeW: mode,
          minFilter: filter,
          magFilter: filter,
          mipmapFilter: flags & 4 ? 'linear' : 'nearest',
          lodMaxClamp: flags & 4 ? 32 : 0,
          compare: flags & 8 ? 'less-equal' : undefined,
        }),
      )
    }
    return this.samplers.get(flags)
  }
  gfxSetFragmentSamplerState(h, sampler, index) {
    const d = this.get(sampler)
    this.get(h).slots[1].samplers[index] = d?.minFilter === 0 ? 1 : 0
  }
  pipeline(e, primitive) {
    const program = e.renderPipelineState
    const depth = e.depthStencilState
    const key = [
      primitive,
      e.cullMode,
      e.frontFacingWinding,
      e.depthFormat,
      depth?.depthWriteEnabled,
      depth?.depthCompareFunction,
      ...e.formats,
    ].join('/')
    if (!program.variants.has(key)) {
      const [v, f] = program.stages
      const targets = e.formats.map((format, index) => {
        const c = program.colors[index]
        const blend = c?.blendingEnabled
          ? {
              color: {
                srcFactor: factors[c.sourceRGBBlendFactor],
                dstFactor: factors[c.destinationRGBBlendFactor],
              },
              alpha: {
                srcFactor: factors[c.sourceAlphaBlendFactor],
                dstFactor: factors[c.destinationAlphaBlendFactor],
              },
            }
          : undefined
        return { format, blend }
      })
      const pipeline = this.device.createRenderPipeline({
        label: v.name + '/' + (f?.name || 'depth'),
        layout: 'auto',
        vertex: { module: v.module, entryPoint: v.name },
        fragment: f ? { module: f.module, entryPoint: f.name, targets } : undefined,
        primitive: {
          topology: topology[primitive],
          frontFace: e.frontFacingWinding ? 'ccw' : 'cw',
          cullMode: ['none', 'front', 'back'][e.cullMode || 0],
        },
        depthStencil: e.depthFormat
          ? {
              format: e.depthFormat,
              depthWriteEnabled: !!depth?.depthWriteEnabled,
              depthCompare: compares[depth?.depthCompareFunction ?? 7],
            }
          : undefined,
      })
      program.variants.set(key, pipeline)
    }
    return program.variants.get(key)
  }
  bind(e, program, pipeline) {
    e.pass.setPipeline(pipeline)
    program.stages.forEach((s, i) => {
      if (!s) return
      const table = e.slots[i]
      const entries = []
      for (const [index, [kind, slot, flags]] of Object.entries(s.slots)) {
        const binding = Number(index)
        let resource
        if (kind === 0) resource = this.sampler(flags || table.samplers[slot] || 0)
        else if (kind === 2 || kind === 3) {
          const t = table.textures[slot]
          if (!t && kind === 2) {
            // The untextured quad path still declares a sampled binding.
            if (!this.white) {
              const id = this.gfxCreateTexture(0, this.gfxTexture2D(70, 1, 1, 0))
              this.white = this.get(id)
              this.device.queue.writeTexture(
                { texture: this.white.texture },
                new Uint8Array([255, 255, 255, 255]),
                {},
                [1, 1],
              )
            }
            resource = this.white.view
          } else resource = kind === 3 ? t.texture.createView({ mipLevelCount: 1 }) : t.view
        } else {
          const b = table.buffers[slot]
          if (!b) throw Error(s.name + ' has no buffer in slot ' + slot)
          if (!b.ref) resource = b
          else if (b.offset % 256 !== 0 || kind === 6) {
            resource = this.snapshot(b.ref.address + b.offset, b.ref.length - b.offset)
          } else resource = { buffer: this.upload(b.ref), offset: b.offset }
        }
        entries.push({ binding, resource })
      }
      if (entries.length)
        e.pass.setBindGroup(
          i,
          this.device.createBindGroup({
            label: s.name,
            layout: pipeline.getBindGroupLayout(i),
            entries,
          }),
        )
    })
  }
  gfxDrawInstanced(h, primitive, start, count, instances) {
    const e = this.get(h)
    this.bind(e, e.renderPipelineState, this.pipeline(e, primitive))
    e.pass.draw(count, instances, start)
    this.draws++
  }
  gfxDraw(h, primitive, start, count) {
    this.gfxDrawInstanced(h, primitive, start, count, 1)
  }
  gfxDrawMesh(h, mesh, count) {
    this.gfxDraw(h, 3, 0, count)
  }
  gfxDrawQuad(h, data, sampler, texture) {
    this.gfxSetVertexBytes(h, data, 56 * 4, 0)
    this.gfxSetFragmentSamplerState(h, sampler, 0)
    this.gfxSetFragmentTexture(h, texture, 0)
    this.gfxDraw(h, 3, 0, 6)
  }
  gfxDrawIndexed(h, primitive, count, type, indices, offset) {
    const e = this.get(h)
    this.bind(e, e.renderPipelineState, this.pipeline(e, primitive))
    e.pass.setIndexBuffer(this.upload(this.get(indices)), type ? 'uint32' : 'uint16', offset)
    e.pass.drawIndexed(count)
    this.draws++
  }
  gfxDispatch(h, groups) {
    const e = this.get(h)
    this.bind(e, e.computePipelineState, e.computePipelineState.pipeline)
    const size = new DataView(this.module.HEAPU8.buffer, groups, 24)
    e.pass.dispatchWorkgroups(...[0, 8, 16].map((i) => Number(size.getBigInt64(i, true))))
  }
  volumeMipmaps(encoder, texture) {
    this.volumePipelines ??= new Map()
    if (!this.volumePipelines.has(texture.format)) {
      const module = this.device.createShaderModule({
        code: `
        @group(0) @binding(0) var source: texture_3d<f32>;
        @group(0) @binding(1) var linear: sampler;
        @group(0) @binding(2) var destination: texture_storage_3d<${texture.format},write>;
        @compute @workgroup_size(4,4,4)
        fn mip(@builtin(global_invocation_id) p: vec3u) {
          let size=textureDimensions(destination);
          if(any(p>=size)){return;}
          let uv=(vec3f(p)+0.5)/vec3f(size);
          textureStore(destination,p,textureSampleLevel(source,linear,uv,0.0));
        }`,
      })
      this.volumePipelines.set(
        texture.format,
        this.device.createComputePipeline({ layout: 'auto', compute: { module } }),
      )
    }
    const pipeline = this.volumePipelines.get(texture.format)
    const view = (level) => texture.createView({ baseMipLevel: level, mipLevelCount: 1 })
    for (let i = 1; i < texture.mipLevelCount; i++) {
      const pass = encoder.beginComputePass()
      pass.setPipeline(pipeline)
      pass.setBindGroup(
        0,
        this.device.createBindGroup({
          layout: pipeline.getBindGroupLayout(0),
          entries: [
            { binding: 0, resource: view(i - 1) },
            { binding: 1, resource: this.sampler(0) },
            { binding: 2, resource: view(i) },
          ],
        }),
      )
      pass.dispatchWorkgroups(
        ...[texture.width, texture.height, texture.depthOrArrayLayers].map((n) =>
          Math.ceil(Math.max(1, n >> i) / 4),
        ),
      )
      pass.end()
    }
  }
  gfxMipmaps(h, id) {
    const { texture } = this.get(id)
    if (texture.dimension === '3d') return this.volumeMipmaps(this.get(h).cmd.encoder, texture)
    this.mipPipelines ??= new Map()
    if (!this.mipPipelines.has(texture.format)) {
      const module = this.device.createShaderModule({
        code: `
        @group(0) @binding(0) var source: texture_2d<f32>;
        @group(0) @binding(1) var linear: sampler;
        struct Point { @builtin(position) pos: vec4f, @location(0) uv: vec2f }
        @vertex fn vertex(@builtin(vertex_index) n: u32) -> Point {
          let uv=vec2f(f32((n<<1u)&2u),f32(n&2u));
          return Point(vec4f(uv*vec2f(2,-2)+vec2f(-1,1),0,1),uv);
        }
        @fragment fn fragment(p: Point) -> @location(0) vec4f {
          return textureSampleLevel(source,linear,p.uv,0.0);
        }`,
      })
      this.mipPipelines.set(
        texture.format,
        this.device.createRenderPipeline({
          layout: 'auto',
          vertex: { module },
          fragment: { module, targets: [{ format: texture.format }] },
        }),
      )
    }
    const pipeline = this.mipPipelines.get(texture.format)
    const view = (level) => texture.createView({ baseMipLevel: level, mipLevelCount: 1 })
    for (let i = 1; i < texture.mipLevelCount; i++) {
      const pass = this.get(h).cmd.encoder.beginRenderPass({
        colorAttachments: [{ view: view(i), loadOp: 'clear', storeOp: 'store', clearValue: [0, 0, 0, 0] }],
      })
      pass.setPipeline(pipeline)
      pass.setBindGroup(
        0,
        this.device.createBindGroup({
          layout: pipeline.getBindGroupLayout(0),
          entries: [
            { binding: 0, resource: view(i - 1) },
            { binding: 1, resource: this.sampler(0) },
          ],
        }),
      )
      pass.draw(3)
      pass.end()
    }
  }
}

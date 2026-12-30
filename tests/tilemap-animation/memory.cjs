// The byte-buffer subset of runtime/src/ffi/az_ffi.c used by Engine blobs.
// Each test owns a fresh handle space. A stale handle or invalid offset fails
// the test instead of silently reading zero or ignoring a write.
module.exports = () => {
    const buffers = new Map()
    let next = 1n

    function address(handle, offset) {
        const bytes = buffers.get(handle)
        if (!bytes) throw new Error('invalid Engine buffer ' + handle)
        if (offset < 0n || offset >= bytes.length) throw new RangeError('invalid byte offset ' + offset)
        return bytes
    }

    return {
        az_alloc(length) {
            if (length < 0n || length > BigInt(Number.MAX_SAFE_INTEGER)) return 0n
            let bytes
            try {
                bytes = new Uint8Array(Number(length))
            } catch (error) {
                if (error instanceof RangeError) return 0n
                throw error
            }
            const handle = next++
            buffers.set(handle, bytes)
            return handle
        },
        az_free(handle) {
            if (handle !== 0n && !buffers.delete(handle)) throw new Error('invalid Engine free ' + handle)
        },
        az_peek8(handle, offset) {
            return address(handle, offset)[Number(offset)]
        },
        az_poke8(handle, offset, value) {
            address(handle, offset)[Number(offset)] = value
        },
    }
}

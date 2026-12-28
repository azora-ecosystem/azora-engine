import project from './project.mjs'

// A site can serve multiple games, or replace a game at the same URL.
// Neither the release version nor a page's query string identifies a save.
const database = 'azora:' + JSON.stringify([project, new URL('.', import.meta.url).pathname])

function open() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(database, 1)
    request.onupgradeneeded = () => request.result.createObjectStore('files', { keyPath: 'path' })
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

// A successful request can still be rolled back, for example on quota errors.
// JSPI keeps the Azora caller suspended until the transaction itself commits.
function transact(db, mode, operation) {
  return new Promise((resolve, reject) => {
    const tx = db.transaction('files', mode, { durability: 'strict' })
    tx.onabort = () => reject(tx.error || Error('File transaction aborted'))
    const request = operation(tx.objectStore('files'))
    tx.oncomplete = () => resolve(request.result)
  })
}

export class Storage {
  async restore(fs) {
    this.fs = fs
    try {
      this.db = await open()
      this.db.onversionchange = () => this.close()
      const files = await transact(this.db, 'readonly', (store) => store.getAll())
      for (const { path, data } of files) {
        const parent = path.slice(0, path.lastIndexOf('/'))
        if (parent) fs.mkdirTree(parent)
        fs.writeFile(path, data)
      }
    } catch (error) {
      // Keep playing if storage is blocked, but never acknowledge writes over
      // an unreadable database or silently substitute volatile saves.
      this.close()
      console.warn('Persistent files unavailable. Saving disabled.', error)
    }
  }

  close() {
    this.db?.close()
    this.db = null
    this.fs = null
  }

  async commit(temporary, target) {
    if (!this.db) return 0
    const fs = this.fs
    try {
      const { path, node } = fs.lookupPath(target, { noent_okay: true })
      if (node && !fs.isFile(node.mode)) return 0
      const data = fs.readFile(temporary)
      await transact(this.db, 'readwrite', (store) => store.put({ path, data }))
      // The engine always writes a sibling temporary file. Publish it only
      // after success so a rejected transaction leaves the old file readable.
      fs.rename(temporary, path)
      return 1
    } catch (error) {
      console.warn('Could not save', target, error)
      return 0
    }
  }

  async remove(target) {
    if (!this.db) return 0
    const fs = this.fs
    try {
      const { path, node } = fs.lookupPath(target, { noent_okay: true })
      if (!node) return 0
      if (fs.isDir(node.mode)) {
        // Empty directories are session-local and recreated from file paths.
        fs.rmdir(path)
      } else {
        if (!fs.isFile(node.mode)) return 0
        await transact(this.db, 'readwrite', (store) => store.delete(path))
        fs.unlink(path)
      }
      return 1
    } catch (error) {
      console.warn('Could not remove', target, error)
      return 0
    }
  }
}

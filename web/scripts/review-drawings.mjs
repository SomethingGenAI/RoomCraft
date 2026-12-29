// Run only from the operator's checkout. No network, credentials or runtime catalogue.
import { spawnSync } from 'node:child_process'
import { writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { createServer } from 'vite'

const paths = process.argv.slice(2).map(path => resolve(process.env.INIT_CWD || process.cwd(), path))
if (![3,4].includes(paths.length) || !paths[2].endsWith('.html')) {
  console.error('Usage: npm run catalogue:drawings -- catalogue.json media.json new-sheet.html [collection-directory]')
  process.exit(1)
}
const [catalogue, media, output, collection] = paths
const web = resolve(import.meta.dirname, '..')
// Run the existing environment directly, including in checkout paths containing a colon.
const env = resolve(web, '..', process.env.UV_PROJECT_ENVIRONMENT || '.venv')
const python = resolve(env, process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
const result = spawnSync(python, [
  '-m', 'roomcraft_api.catalogue_operator',
  'drawings', catalogue, '--media', media,
  ...(collection ? ['--collection', collection] : []),
], { cwd: resolve(web, '..'), encoding: 'utf8', maxBuffer: 8_000_000 })
if (result.status !== 0) {
  console.error(result.error?.code === 'ENOENT'
    ? 'Python environment missing. Run uv sync from the repository root.'
    : 'Drawing review failed. Check the staged catalogue, media and collection receipts.')
  process.exit(1)
}

// Use the real React renderer, offline. Keep the product data outside the public web build.
const vite = await createServer({
  root: web, configFile: false, envDir: false, logLevel: 'error',
  server: { middlewareMode: true, hmr: false, ws: false, watch: null },
  optimizeDeps: { noDiscovery: true },
})
try {
  const { drawingSheet } = await vite.ssrLoadModule('/scripts/drawing-sheet.tsx')
  const { html, report } = drawingSheet(JSON.parse(result.stdout))
  writeFileSync(output, html, { flag: 'wx', mode: 0o600 })
  console.log(report)
} catch (error) {
  if (error.code !== 'EEXIST') throw error
  console.error('The review sheet already exists. Choose a new filename.')
  process.exitCode = 1
} finally {
  await vite.close()
}

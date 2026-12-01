/**
 * Runs Depth Anything V2 Small on one photo, off the main thread. Input: the photo as an
 * ImageBitmap. Output: relative inverse depth (larger = nearer) at the model's resolution.
 * The model and runtime are served by the app itself; nothing leaves the browser.
 */
import * as ort from 'onnxruntime-web/wasm'
import type { DepthRequest, DepthResponse } from './depthMessages'

const MODEL_URL = '/models/depth-anything-v2-small/model.onnx'
const LONG_SIDE = 392 // multiple of the model's 14 px patch size
const MEAN = [.485, .456, .406], STD = [.229, .224, .225]

ort.env.wasm.numThreads = 1 // no cross-origin isolation, so no shared-memory threads
let session: Promise<ort.InferenceSession> | null = null

// The worker scope, typed locally so the app's DOM types stay untouched.
const scope = self as unknown as {
  onmessage: (event: MessageEvent<DepthRequest>) => void
  postMessage: (message: DepthResponse, transfer?: Transferable[]) => void
}

scope.onmessage = async ({ data }: MessageEvent<DepthRequest>) => {
  const started = performance.now()
  try {
    session ??= ort.InferenceSession.create(MODEL_URL, { executionProviders: ['wasm'] })
    const { image } = data
    const scale = LONG_SIDE / Math.max(image.width, image.height)
    const width = Math.max(14, Math.round(image.width * scale / 14) * 14)
    const height = Math.max(14, Math.round(image.height * scale / 14) * 14)
    const canvas = new OffscreenCanvas(width, height)
    const ctx = canvas.getContext('2d')!
    ctx.drawImage(image, 0, 0, width, height)
    image.close()
    const rgba = ctx.getImageData(0, 0, width, height).data
    const input = new Float32Array(3 * width * height)
    for (let i = 0; i < width * height; i++) {
      for (let c = 0; c < 3; c++) input[c * width * height + i] = (rgba[i * 4 + c] / 255 - MEAN[c]) / STD[c]
    }
    const run = await (await session).run({ pixel_values: new ort.Tensor('float32', input, [1, 3, height, width]) })
    const output = run.predicted_depth
    const [h, w] = output.dims.slice(-2)
    const values = Float32Array.from(output.data as Float32Array)
    if (!values.every(Number.isFinite)) throw new Error('The depth model returned invalid values.')
    const reply: DepthResponse = { id: data.id, ok: true, width: w, height: h, data: values, ms: Math.round(performance.now() - started) }
    scope.postMessage(reply, [values.buffer])
  } catch (error) {
    session = null
    const reply: DepthResponse = { id: data.id, ok: false, error: error instanceof Error ? error.message : String(error) }
    scope.postMessage(reply)
  }
}

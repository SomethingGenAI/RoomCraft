/** Messages between the photo view and the depth worker. */
export type DepthRequest = { id: number; image: ImageBitmap }
export type DepthResponse =
  | { id: number; ok: true; width: number; height: number; data: Float32Array; ms: number }
  | { id: number; ok: false; error: string }

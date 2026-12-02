import { ownedRects } from '../../plan/model/room'
import type { RoomDraft } from '../../plan/model/room'
import { isMockFurniture } from '../mocks'
import { studioProducts } from '../products'
import { imageOf, NEAR_CM, rotationMatrix, toCamera } from './camera'
import type { Camera, Vec3 } from './camera'
import { modelParts, occluderParts } from './models'
import type { Part } from './models'
import { photoAboveShell, photoDepth, photoInFront, rayDirection, shellExit } from './depth'
import type { DepthFit, DepthMap } from './depth'

/** One piece of furniture as an axis-aligned box in plan cm. */
export type Box = {
  id: string; x0: number; y0: number; x1: number; y1: number; h: number; added: boolean
  /** Item-frame size and facing, for drawing a model of the piece. */
  label: string; w: number; d: number; rotation: number
}
type Point = { u: number; v: number }
/** What a painted box covers in the photo, nearest last; used for hit tests. */
export type Painted = { id: string; added: boolean; hull: Point[]; depthHidden?: number; mask?: Mask | null; shapes?: Point[][] }

export function boxes(room: RoomDraft): Box[] {
  return ownedRects(room).map(rect => {
    const item = room.owned_items.find(owned => owned.id === rect.id)!
    return {
      id: rect.id, x0: rect.x_cm, y0: rect.y_cm, x1: rect.x_cm + rect.w_cm, y1: rect.y_cm + rect.d_cm, h: item.height_cm,
      added: isMockFurniture(rect.id), label: kindLabel(item), w: item.w_cm, d: item.d_cm, rotation: item.placement?.rotation ?? 0,
    }
  })
}

/** Products are named after the product (e.g. LINNMON); their preset says what kind of piece it is. */
function kindLabel(item: RoomDraft['owned_items'][number]): string {
  const product = studioProducts.find(product => product.id === (item as { product_id?: string }).product_id)
  return product?.preset.name ?? item.label ?? ''
}

type Face = { corners: Vec3[]; normal: Vec3; shade: number }
type Solid = { x0: number; y0: number; x1: number; y1: number; z0: number; z1: number }
/** Faces with outward normals; shade is a fixed light from the top wall's windows, above. */
function faces(b: Solid): Face[] {
  const p = (x: number, y: number, z: number): Vec3 => [x, y, z]
  return [
    { corners: [p(b.x0, b.y0, b.z1), p(b.x1, b.y0, b.z1), p(b.x1, b.y1, b.z1), p(b.x0, b.y1, b.z1)], normal: [0, 0, 1], shade: 1 },
    { corners: [p(b.x0, b.y0, b.z0), p(b.x1, b.y0, b.z0), p(b.x1, b.y0, b.z1), p(b.x0, b.y0, b.z1)], normal: [0, -1, 0], shade: .9 },
    { corners: [p(b.x1, b.y1, b.z0), p(b.x0, b.y1, b.z0), p(b.x0, b.y1, b.z1), p(b.x1, b.y1, b.z1)], normal: [0, 1, 0], shade: .72 },
    { corners: [p(b.x0, b.y1, b.z0), p(b.x0, b.y0, b.z0), p(b.x0, b.y0, b.z1), p(b.x0, b.y1, b.z1)], normal: [-1, 0, 0], shade: .84 },
    { corners: [p(b.x1, b.y0, b.z0), p(b.x1, b.y1, b.z0), p(b.x1, b.y1, b.z1), p(b.x1, b.y0, b.z1)], normal: [1, 0, 0], shade: .76 },
  ]
}
const solid = (b: Box): Solid => ({ x0: b.x0, y0: b.y0, x1: b.x1, y1: b.y1, z0: 0, z1: b.h })

/** Faces of a solid that look towards the camera, projected and clipped. */
function visibleFaces(camera: Camera, s: Solid, m: ReturnType<typeof rotationMatrix>) {
  return faces(s).filter(face => {
    const c = face.corners.reduce<Vec3>((sum, p) => [sum[0] + p[0] / 4, sum[1] + p[1] / 4, sum[2] + p[2] / 4], [0, 0, 0])
    return (camera.centre[0] - c[0]) * face.normal[0] + (camera.centre[1] - c[1]) * face.normal[1] + (camera.centre[2] - c[2]) * face.normal[2] > 0
  }).map(face => ({ face, poly: projectPolygon(camera, face.corners, m) })).filter(entry => entry.poly.length >= 3)
}

/** Project a polygon, clipping it at the near plane so walls behind the camera stay sane. */
export function projectPolygon(camera: Camera, corners: Vec3[], m = rotationMatrix(camera.rotation)): Point[] {
  const local = corners.map(corner => toCamera(camera, corner, m))
  const clipped: Vec3[] = []
  for (let i = 0; i < local.length; i++) {
    const a = local[i], b = local[(i + 1) % local.length]
    const ina = a[2] >= NEAR_CM, inb = b[2] >= NEAR_CM
    if (ina) clipped.push(a)
    if (ina !== inb) {
      const t = (NEAR_CM - a[2]) / (b[2] - a[2])
      clipped.push([a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), NEAR_CM])
    }
  }
  return clipped.map(point => imageOf(camera, point))
}

function hull(points: Point[]): Point[] {
  const sorted = [...points].sort((a, b) => a.u - b.u || a.v - b.v)
  if (sorted.length < 3) return sorted
  const cross = (o: Point, a: Point, b: Point) => (a.u - o.u) * (b.v - o.v) - (a.v - o.v) * (b.u - o.u)
  const lower: Point[] = [], upper: Point[] = []
  for (const p of sorted) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop()
    lower.push(p)
  }
  for (const p of sorted.reverse()) {
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop()
    upper.push(p)
  }
  return [...lower.slice(0, -1), ...upper.slice(0, -1)]
}

export function inside(polygon: Point[], u: number, v: number): boolean {
  let hit = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const a = polygon[i], b = polygon[j]
    if ((a.v > v) !== (b.v > v) && u < (b.u - a.u) * (v - a.v) / (b.v - a.v) + a.u) hit = !hit
  }
  return hit
}

type Bounds = { u0: number; v0: number; u1: number; v1: number }
function bounds(poly: Point[]): Bounds {
  return { u0: Math.min(...poly.map(p => p.u)), v0: Math.min(...poly.map(p => p.v)), u1: Math.max(...poly.map(p => p.u)), v1: Math.max(...poly.map(p => p.v)) }
}
/** Intersection of two boxes, clamped to whole photo pixels; null if they do not meet. */
function overlap(a: Bounds, b: Bounds): Bounds | null {
  const r = { u0: Math.floor(Math.max(a.u0, b.u0, 0)), v0: Math.floor(Math.max(a.v0, b.v0, 0)), u1: Math.ceil(Math.min(a.u1, b.u1)), v1: Math.ceil(Math.min(a.v1, b.v1)) }
  return r.u1 > r.u0 && r.v1 > r.v0 ? r : null
}

type Paint = {
  ctx: CanvasRenderingContext2D
  image: CanvasImageSource
  camera: Camera
  /** Canvas pixels per photo pixel, and where the photo starts on the canvas. */
  scale: number; left: number; top: number
  boxes: Box[]
  selected?: string
  /** Existing furniture this photo confirms; only these hide new pieces behind them. */
  occluders: Set<string>
  /** New pieces whose current spot breaks a draft rule; outlined in red. */
  invalid: Set<string>
  /** Depth of the photo with its fitted scale: hides new pieces behind anything nearer. */
  depth?: { map: DepthMap; fit: DepthFit }
  /** The piece being dragged right now: its depth mask is computed at half resolution to stay smooth. */
  moving?: string
}

const outline = (ctx: CanvasRenderingContext2D, poly: Point[], toCanvas: (p: Point) => [number, number]) => {
  ctx.beginPath()
  poly.forEach((p, i) => (i ? ctx.lineTo : ctx.moveTo).call(ctx, ...toCanvas(p)))
  ctx.closePath()
}

/** Parts of one model, far parts first so nearer legs and backs cover them. */
function paintParts(ctx: CanvasRenderingContext2D, camera: Camera, m: ReturnType<typeof rotationMatrix>, parts: Part[], toCanvas: (p: Point) => [number, number]) {
  const ordered = parts.map(part => ({ part, depth: toCamera(camera, [(part.x0 + part.x1) / 2, (part.y0 + part.y1) / 2, (part.z0 + part.z1) / 2], m)[2] }))
    .sort((a, b) => b.depth - a.depth)
  for (const { part } of ordered) {
    for (const { face, poly } of visibleFaces(camera, part, m)) {
      outline(ctx, poly, toCanvas)
      const [r, g, b] = part.colour.map(channel => Math.round(channel * face.shade))
      ctx.fillStyle = `rgb(${r}, ${g}, ${b})`
      ctx.fill()
      ctx.strokeStyle = 'rgba(40, 30, 20, .28)'
      ctx.lineWidth = .75
      ctx.stroke()
    }
  }
}

/**
 * Draw the photo, then new furniture as shaded boxes. Existing furniture from the plan is
 * already in the photo: where it stands in front of a new piece, the photo's own pixels are
 * drawn again on top, so the new piece appears behind it. Far boxes are painted first.
 */
export function paintPhoto({ ctx, image, camera, scale, left, top, boxes, selected, occluders, invalid, depth, moving }: Paint): Painted[] {
  const toCanvas = (p: Point): [number, number] => [left + p.u * scale, top + p.v * scale]
  const width = camera.width * scale, height = camera.height * scale
  ctx.drawImage(image, left, top, width, height)
  const m = rotationMatrix(camera.rotation)
  const ordered = boxes.map(box => ({ box, depth: toCamera(camera, [(box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2, box.h / 2], m)[2] }))
    .filter(entry => entry.depth > NEAR_CM)
    .sort((a, b) => b.depth - a.depth)
  const painted: Painted[] = []
  ctx.save()
  ctx.beginPath(); ctx.rect(left, top, width, height); ctx.clip()
  for (const { box } of ordered) {
    // Existing furniture is already in the photo. With depth, the photo itself says what is in front,
    // with its real shape: a plan box (a bed stored 88 cm tall along its whole length) would wrongly
    // cover new pieces. Without depth, confirmed plan furniture is the best estimate; unconfirmed
    // pieces (a chair that moved) are never used.
    if (!box.added && (depth || !occluders.has(box.id))) continue
    const silhouette = hull(visibleFaces(camera, solid(box), m).flatMap(entry => entry.poly))
    if (silhouette.length < 3) continue
    if (!box.added) {
      // Redraw the photo's own pixels only inside the piece's likely shape (see occluderParts) and
      // only where it covers new furniture behind it.
      const shapes = occluderParts(box.label, box.x0, box.y0, box.w, box.d, box.h, box.rotation)
        .map(part => hull(visibleFaces(camera, part, m).flatMap(entry => entry.poly))).filter(shape => shape.length >= 3)
      if (!shapes.length) continue
      const area = bounds(shapes.flat())
      const behind = painted.filter(entry => entry.added).map(entry => overlap(area, bounds(entry.hull))).filter(Boolean) as Bounds[]
      if (behind.length) {
        const sw = image instanceof HTMLImageElement ? image.naturalWidth : (image as HTMLCanvasElement).width
        const ratio = sw / camera.width
        ctx.save()
        // All hulls wind the same way, so one path with several shapes clips to their union.
        ctx.beginPath()
        for (const shape of shapes) { shape.forEach((p, i) => (i ? ctx.lineTo : ctx.moveTo).call(ctx, ...toCanvas(p))); ctx.closePath() }
        ctx.clip()
        for (const r of behind) {
          ctx.drawImage(image, r.u0 * ratio, r.v0 * ratio, (r.u1 - r.u0) * ratio, (r.v1 - r.v0) * ratio,
            left + r.u0 * scale, top + r.v0 * scale, (r.u1 - r.u0) * scale, (r.v1 - r.v0) * scale)
        }
        ctx.restore()
      }
      painted.push({ id: box.id, added: false, hull: silhouette, shapes })
    } else {
      // Soft contact shadow, then the faces.
      for (const [grow, alpha] of [[SHADOW_GROW_CM, .1], [3, .14], [0, .18]] as const) {
        const floor = projectPolygon(camera, [[box.x0 - grow, box.y0 - grow, 0], [box.x1 + grow, box.y0 - grow, 0], [box.x1 + grow, box.y1 + grow, 0], [box.x0 - grow, box.y1 + grow, 0]], m)
        if (floor.length < 3) continue
        outline(ctx, floor, toCanvas)
        ctx.fillStyle = `rgba(40, 28, 16, ${alpha})`
        ctx.fill()
      }
      const parts = modelParts(box.label, box.x0, box.y0, box.w, box.d, box.h, box.rotation)
      paintParts(ctx, camera, m, parts, toCanvas)
      if (box.id === selected && !invalid.has(box.id)) {
        outline(ctx, silhouette, toCanvas)
        ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 4; ctx.stroke()
        ctx.strokeStyle = '#8a5a35'; ctx.lineWidth = 2; ctx.stroke()
      }
      // Anything the photo shows nearer (a chair, a plant, people) covers the piece and its outline.
      let depthHidden = 0, mask: Mask | null = null
      if (depth) {
        // The mask also covers the contact shadow, which lies on the floor around the piece.
        const shadow = projectPolygon(camera, shadowFootprint(box).map(([x, y]) => [x, y, 0] as Vec3), m)
        mask = depthMask(camera, m, parts, [...silhouette, ...shadow], depth, box, box.id === moving ? 2 : 1)
        if (mask) { drawThroughMask(ctx, image, camera, mask, scale, left, top); depthHidden = mask.hidden }
      }
      painted.push({ id: box.id, added: true, hull: silhouette, depthHidden, mask })
    }
  }
  // Invalid spots are drawn last so furniture in front can never hide the warning.
  for (const entry of painted.filter(entry => entry.added && invalid.has(entry.id))) {
    outline(ctx, entry.hull, toCanvas)
    ctx.fillStyle = 'rgba(200, 40, 30, .14)'; ctx.fill()
    ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 4; ctx.stroke()
    ctx.strokeStyle = '#c8281e'; ctx.lineWidth = 2.5; ctx.stroke()
  }
  ctx.restore()
  return painted
}

/** Point where a photo pixel's ray first meets a box, for dragging at the grabbed height. */
export function rayHit(camera: Camera, box: Box, u: number, v: number): Vec3 | null {
  const m = rotationMatrix(camera.rotation)
  const local: Vec3 = [(u - camera.width / 2) / camera.f, (v - camera.height / 2) / camera.f, 1]
  const dir: Vec3 = [
    m[0] * local[0] + m[3] * local[1] + m[6] * local[2],
    -(m[1] * local[0] + m[4] * local[1] + m[7] * local[2]),
    m[2] * local[0] + m[5] * local[1] + m[8] * local[2],
  ]
  const lo: Vec3 = [box.x0, box.y0, 0], hi: Vec3 = [box.x1, box.y1, box.h]
  let near = 0, far = Infinity
  for (let axis = 0; axis < 3; axis++) {
    if (Math.abs(dir[axis]) < 1e-12) {
      if (camera.centre[axis] < lo[axis] || camera.centre[axis] > hi[axis]) return null
      continue
    }
    let t0 = (lo[axis] - camera.centre[axis]) / dir[axis], t1 = (hi[axis] - camera.centre[axis]) / dir[axis]
    if (t0 > t1) [t0, t1] = [t1, t0]
    near = Math.max(near, t0); far = Math.min(far, t1)
    if (near > far) return null
  }
  return [camera.centre[0] + near * dir[0], camera.centre[1] + near * dir[1], camera.centre[2] + near * dir[2]]
}

// ---- Hiding new furniture behind what the photo shows nearer -----------------------------

/** How far the soft contact shadow reaches beyond a new piece's footprint, in cm. */
export const SHADOW_GROW_CM = 6
/** Floor corners of the contact shadow around a box. */
export function shadowFootprint(box: Box): [number, number][] {
  const g = SHADOW_GROW_CM
  return [[box.x0 - g, box.y0 - g], [box.x1 + g, box.y0 - g], [box.x1 + g, box.y1 + g], [box.x0 - g, box.y1 + g]]
}

/** Cells of the depth map (one cell = one model pixel) where the photo is in front of a piece or its shadow. */
/** cellU and cellV are the size of one depth cell in photo pixels; they differ when the photo's
 * aspect ratio and the model's rounded resolution differ. */
export type Mask = { i0: number; j0: number; width: number; height: number; alpha: Uint8ClampedArray; cellU: number; cellV: number; hidden: number }
const masks = new WeakMap<object, Map<string, Mask | null>>()

/** Nearest hit of a ray (origin + t · dir) with any part; t is the camera-axis depth. */
export function nearestHit(origin: Vec3, dir: Vec3, parts: Part[]): number {
  let best = Infinity
  for (const part of parts) {
    const lo = [part.x0, part.y0, part.z0], hi = [part.x1, part.y1, part.z1]
    let near = 0, far = Infinity
    for (let axis = 0; axis < 3 && near <= far; axis++) {
      if (Math.abs(dir[axis]) < 1e-12) {
        if (origin[axis] < lo[axis] || origin[axis] > hi[axis]) far = -1
        continue
      }
      let t0 = (lo[axis] - origin[axis]) / dir[axis], t1 = (hi[axis] - origin[axis]) / dir[axis]
      if (t0 > t1) [t0, t1] = [t1, t0]
      near = Math.max(near, t0); far = Math.min(far, t1)
    }
    if (near <= far && near < best) best = near
  }
  return best
}

/**
 * For every depth cell inside a new piece's outline, cast a ray, find the piece's nearest surface
 * and compare it with the photo's fitted depth. Cached per piece position and depth fit, so a
 * drag only recomputes the piece being dragged.
 */
/** `outline`: photo points around the piece and its shadow; only cells within their bounds are tested. */
export function depthMask(camera: Camera, m: ReturnType<typeof rotationMatrix>, parts: Part[], outline: Point[], depth: { map: DepthMap; fit: DepthFit }, box: Box, step = 1): Mask | null {
  const key = [step, box.id, box.x0, box.y0, box.x1, box.y1, box.h, box.rotation, ...camera.centre, ...camera.rotation, camera.f].join()
  let byKey = masks.get(depth.fit)
  if (!byKey) { byKey = new Map(); masks.set(depth.fit, byKey) }
  if (byKey.has(key)) return byKey.get(key)!
  const { map, fit } = depth
  const cellU = camera.width / map.width, cellV = camera.height / map.height
  const area = bounds(outline)
  // Two cells of margin so the photo can also be redrawn over the outline drawn on the piece's border.
  const i0 = Math.max(0, Math.floor(area.u0 / cellU) - 2), i1 = Math.min(map.width - 1, Math.ceil(area.u1 / cellU) + 2)
  const j0 = Math.max(0, Math.floor(area.v0 / cellV) - 2), j1 = Math.min(map.height - 1, Math.ceil(area.v1 / cellV) + 2)
  let mask: Mask | null = null
  if (i1 >= i0 && j1 >= j0) {
    const width = i1 - i0 + 1, height = j1 - j0 + 1, front = new Uint8Array(width * height), onPiece = new Uint8Array(width * height)
    const origin = camera.centre
    // With step 2 (while dragging), test every other cell and let it stand for its 2 x 2 block.
    for (let j = j0; j <= j1; j += step) {
      for (let i = i0; i <= i1; i += step) {
        const u = (i + step / 2) * cellU, v = (j + step / 2) * cellV
        const dir = rayDirection(camera, m, u, v)
        let item = nearestHit(origin, dir, parts)
        // Not on the piece: maybe on its contact shadow, which lies on the floor around it.
        if (item === Infinity && dir[2] < 0) {
          const t = -origin[2] / dir[2], x = origin[0] + t * dir[0], y = origin[1] + t * dir[1]
          if (x >= box.x0 - SHADOW_GROW_CM && x <= box.x1 + SHADOW_GROW_CM && y >= box.y0 - SHADOW_GROW_CM && y <= box.y1 + SHADOW_GROW_CM) item = t
        }
        if (item === Infinity) continue
        // Hidden only where the photo is nearer than the piece AND shows more than the empty room:
        // the model reads walls nearer than they are, which once erased pieces standing at a wall.
        const photo = photoDepth(map, fit, i, j)
        const isFront = photoInFront(photo, item) && photoAboveShell(photo, shellExit(origin, dir, fit.shell), fit) ? 1 : 0
        for (let y = j; y < Math.min(j + step, j1 + 1); y++) {
          for (let x = i; x < Math.min(i + step, i1 + 1); x++) {
            onPiece[(y - j0) * width + (x - i0)] = 1
            front[(y - j0) * width + (x - i0)] = isFront
          }
        }
      }
    }
    // A single cell that disagrees with its neighbours is model noise (a reflection, a speck),
    // not an object: keep a cell only if at least two of its four neighbours agree.
    const alpha = new Uint8ClampedArray(width * height)
    let hidden = 0
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const k = y * width + x
        if (!front[k]) continue
        const agree = (x > 0 ? front[k - 1] : 0) + (x < width - 1 ? front[k + 1] : 0) + (y > 0 ? front[k - width] : 0) + (y < height - 1 ? front[k + width] : 0)
        if (agree >= 2) { alpha[k] = 255; hidden++ }
      }
    }
    // The outline and contact shadow reach just past the piece. Next to a hidden cell, also redraw
    // the photo where the piece itself is not drawn: there the photo is all there is, so nothing
    // visible is lost, and the outline no longer shows across the object in front.
    if (hidden) {
      const grown = alpha.slice()
      for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
          const k = y * width + x
          if (alpha[k] || onPiece[k]) continue
          if ((x > 0 && alpha[k - 1]) || (x < width - 1 && alpha[k + 1]) || (y > 0 && alpha[k - width]) || (y < height - 1 && alpha[k + width])) grown[k] = 255
        }
      }
      alpha.set(grown)
    }
    mask = hidden ? { i0, j0, width, height, alpha, cellU, cellV, hidden } : null
  }
  if (byKey.size > 200) byKey.clear()
  byKey.set(key, mask)
  return mask
}

let scratch: { mask: HTMLCanvasElement; layer: HTMLCanvasElement } | null = null
/** Redraw the photo's own pixels where the mask says the photo is in front (soft edges). */
function drawThroughMask(ctx: CanvasRenderingContext2D, image: CanvasImageSource, camera: Camera, mask: Mask, scale: number, left: number, top: number) {
  scratch ??= { mask: document.createElement('canvas'), layer: document.createElement('canvas') }
  const { mask: small, layer } = scratch
  small.width = mask.width; small.height = mask.height
  const smallCtx = small.getContext('2d')
  if (!smallCtx) return
  const pixels = smallCtx.createImageData(mask.width, mask.height)
  for (let k = 0; k < mask.alpha.length; k++) pixels.data[k * 4 + 3] = mask.alpha[k]
  smallCtx.putImageData(pixels, 0, 0)
  const u0 = mask.i0 * mask.cellU, v0 = mask.j0 * mask.cellV, uw = mask.width * mask.cellU, vh = mask.height * mask.cellV
  const transform = ctx.getTransform(), dpr = transform.a || 1
  const width = Math.max(1, Math.round(uw * scale * dpr)), height = Math.max(1, Math.round(vh * scale * dpr))
  layer.width = width; layer.height = height
  const layerCtx = layer.getContext('2d')
  if (!layerCtx) return
  layerCtx.imageSmoothingEnabled = true
  layerCtx.drawImage(small, 0, 0, width, height)
  layerCtx.globalCompositeOperation = 'source-in'
  const sw = image instanceof HTMLImageElement ? image.naturalWidth : (image as HTMLCanvasElement).width
  const ratio = sw / camera.width
  layerCtx.drawImage(image, u0 * ratio, v0 * ratio, uw * ratio, vh * ratio, 0, 0, width, height)
  ctx.drawImage(layer, left + u0 * scale, top + v0 * scale, uw * scale, vh * scale)
}

/** Whether a photo pixel of a new piece is covered by something the photo shows nearer. */
export function hiddenAt(entry: Painted, u: number, v: number): boolean {
  const mask = entry.mask
  if (!mask) return false
  const i = Math.floor(u / mask.cellU) - mask.i0, j = Math.floor(v / mask.cellV) - mask.j0
  return i >= 0 && j >= 0 && i < mask.width && j < mask.height && mask.alpha[j * mask.width + i] > 0
}

import { ownedRects } from '../../plan/model/room'
import type { RoomDraft } from '../../plan/model/room'
import { isMockFurniture } from '../mocks'
import { imageOf, NEAR_CM, rotationMatrix, toCamera } from './camera'
import type { Camera, Vec3 } from './camera'
import { modelParts } from './models'
import type { Part } from './models'

/** One piece of furniture as an axis-aligned box in plan cm. */
export type Box = {
  id: string; x0: number; y0: number; x1: number; y1: number; h: number; added: boolean
  /** Item-frame size and facing, for drawing a model of the piece. */
  label: string; w: number; d: number; rotation: number
}
type Point = { u: number; v: number }
/** What a painted box covers in the photo, nearest last; used for hit tests. */
export type Painted = { id: string; added: boolean; hull: Point[] }

export function boxes(room: RoomDraft): Box[] {
  return ownedRects(room).map(rect => {
    const item = room.owned_items.find(owned => owned.id === rect.id)!
    return {
      id: rect.id, x0: rect.x_cm, y0: rect.y_cm, x1: rect.x_cm + rect.w_cm, y1: rect.y_cm + rect.d_cm, h: item.height_cm,
      added: isMockFurniture(rect.id), label: item.label ?? '', w: item.w_cm, d: item.d_cm, rotation: item.placement?.rotation ?? 0,
    }
  })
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
export function paintPhoto({ ctx, image, camera, scale, left, top, boxes, selected, occluders, invalid }: Paint): Painted[] {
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
    // Unconfirmed existing furniture is neither drawn nor clickable: the photo shows what is really there.
    if (!box.added && !occluders.has(box.id)) continue
    const silhouette = hull(visibleFaces(camera, solid(box), m).flatMap(entry => entry.poly))
    if (silhouette.length < 3) continue
    if (!box.added) {
      // Redraw the photo's own pixels only where this piece covers new furniture behind it.
      const area = bounds(silhouette)
      const behind = painted.filter(entry => entry.added).map(entry => overlap(area, bounds(entry.hull))).filter(Boolean) as Bounds[]
      if (behind.length) {
        const sw = image instanceof HTMLImageElement ? image.naturalWidth : (image as HTMLCanvasElement).width
        const ratio = sw / camera.width
        ctx.save()
        outline(ctx, silhouette, toCanvas)
        ctx.clip()
        for (const r of behind) {
          ctx.drawImage(image, r.u0 * ratio, r.v0 * ratio, (r.u1 - r.u0) * ratio, (r.v1 - r.v0) * ratio,
            left + r.u0 * scale, top + r.v0 * scale, (r.u1 - r.u0) * scale, (r.v1 - r.v0) * scale)
        }
        ctx.restore()
      }
    } else {
      // Soft contact shadow, then the faces.
      for (const [grow, alpha] of [[6, .1], [3, .14], [0, .18]] as const) {
        const floor = projectPolygon(camera, [[box.x0 - grow, box.y0 - grow, 0], [box.x1 + grow, box.y0 - grow, 0], [box.x1 + grow, box.y1 + grow, 0], [box.x0 - grow, box.y1 + grow, 0]], m)
        if (floor.length < 3) continue
        outline(ctx, floor, toCanvas)
        ctx.fillStyle = `rgba(40, 28, 16, ${alpha})`
        ctx.fill()
      }
      paintParts(ctx, camera, m, modelParts(box.label, box.x0, box.y0, box.w, box.d, box.h, box.rotation), toCanvas)
      if (box.id === selected && !invalid.has(box.id)) {
        outline(ctx, silhouette, toCanvas)
        ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 4; ctx.stroke()
        ctx.strokeStyle = '#8a5a35'; ctx.lineWidth = 2; ctx.stroke()
      }
    }
    painted.push({ id: box.id, added: box.added, hull: silhouette })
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

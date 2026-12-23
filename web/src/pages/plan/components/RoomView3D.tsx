import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { solidGeometry } from '../drawing/solidGeometry'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { editableRects, moveItem, roomSize } from '../model/room'
import type { Rect, RoomDraft } from '../model/room'
import { snapToWalls } from '../interaction/snapToWalls'
import { clickTogglesDoor, conflictIds, cutawayOpacity, doorSwings, pickHit, roomSlopes, roomSolids } from '../model/scene3d'
import type { DoorSwing, Slope, Solid } from '../model/scene3d'
import { accessMarkers3d } from '../drawing/accessMarkers3d'

type Props = {
  room: RoomDraft; saved: RoomDraft; selected?: string
  onSelect: (id: string) => void; onPreview: (room: RoomDraft) => void; onCommit: (room: RoomDraft) => void
  /** Same keyboard handling as the 2D canvas: arrows move, Delete/Backspace remove with confirmation, undo/redo. */
  onKeyDown: (event: React.KeyboardEvent<HTMLElement>) => void
  /** Drops from the library: which data the plan accepts, and where on the floor (cm) it landed. */
  canDrop: (data: DataTransfer) => boolean
  onDropAt: (data: DataTransfer, point: { x: number; y: number }) => void
  /** Which pieces a click may select (Furnish: furniture only) and which may be dragged (not locked ones). */
  canSelect?: (id: string) => boolean
  canMove?: (id: string) => boolean
  showAccessSides?: boolean
}
type Drag = { pointer: number; id: string; source: RoomDraft; item: Rect; start: { x: number; y: number }; next?: RoomDraft; moved: boolean }
/** Pointer travel (px) before a press becomes a drag, and the wall-snap distance (cm), as in 2D. */
const DRAG_PX = 4
const SNAP_CM = 5
const FLOOR = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0)

/** Plan cm (x right, y down, z up) to three.js metres (x right, y up, z towards the viewer). */
const M = .01
/** Outward normal of each wall in three.js axes, for cutting away walls between camera and room. */
const WALL_NORMALS = [new THREE.Vector3(0, 0, -1), new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0)]

/** Selection is a soft blue (tint, glow and outline); conflicts use the 2D plan's red and win over selection. */
const SELECTED = new THREE.Color('#4a8fe0')
const CONFLICT = new THREE.Color('#d85b5b')

function boxMesh(solid: Solid, state: 'normal' | 'selected' | 'conflict'): THREE.Mesh {
  const size = [solid.x1 - solid.x0, solid.z1 - solid.z0, solid.y1 - solid.y0].map(v => Math.max(v, .1) * M)
  const colour = new THREE.Color(`rgb(${solid.colour.join(',')})`)
  // A conflicting piece is tinted red even while selected, so the cause of an error is never hidden.
  if (state === 'conflict') colour.lerp(CONFLICT, .55)
  else if (state === 'selected') colour.lerp(SELECTED, .3)
  const material = new THREE.MeshStandardMaterial({
    color: colour, roughness: solid.kind === 'glass' ? .1 : .85,
    transparent: solid.opacity !== undefined, opacity: solid.opacity ?? 1, depthWrite: solid.opacity === undefined,
    emissive: state === 'normal' ? new THREE.Color(0) : state === 'conflict' ? CONFLICT : SELECTED,
    emissiveIntensity: state === 'conflict' ? .35 : state === 'selected' ? .22 : 0,
  })
  const geometry = solidGeometry(size[0], size[1], size[2], solid.shape)
  const mesh = new THREE.Mesh(geometry, material)
  if (state !== 'normal' && solid.kind !== 'reserved') {
    const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geometry, 30), new THREE.LineBasicMaterial({ color: state === 'conflict' ? CONFLICT : SELECTED }))
    edges.userData = { outline: true }
    mesh.add(edges)
  }
  mesh.position.set((solid.x0 + solid.x1) / 2 * M, (solid.z0 + solid.z1) / 2 * M, (solid.y0 + solid.y1) / 2 * M)
  const cutawayWall = solid.wall !== undefined && solid.kind !== 'door'
  // A fading wall would still cast a solid shadow and make it pop at zero opacity.
  mesh.castShadow = !cutawayWall && solid.kind !== 'reserved' && solid.kind !== 'glass' && solid.kind !== 'floor'
  mesh.receiveShadow = true
  mesh.userData = { id: solid.id, kind: solid.kind, wall: solid.wall, baseOpacity: solid.opacity }
  return mesh
}

/** The slope as a translucent quad from the knee wall up to full height. */
function slopeMesh(slope: Slope, w: number, d: number): THREE.Mesh {
  const along = slope.wall % 2 === 0 ? w : d
  const corners: Array<[number, number, number]> = [[0, 0, slope.low_cm], [along, 0, slope.low_cm], [along, slope.full_at_cm, slope.ceiling_cm], [0, slope.full_at_cm, slope.ceiling_cm]]
  // (t along the wall, s into the room) to plan x, y.
  const plan = ([t, s, z]: [number, number, number]) => [[t, s], [w - s, t], [w - t, d - s], [s, d - t]][slope.wall].concat(z)
  const points = corners.map(plan).map(([x, y, z]) => [x * M, z * M, y * M]).flat()
  const geometry = new THREE.BufferGeometry()
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3))
  geometry.setIndex([0, 1, 2, 0, 2, 3])
  geometry.computeVertexNormals()
  const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color: '#f5f3ef', side: THREE.DoubleSide, transparent: true, opacity: .55, depthWrite: false }))
  mesh.userData = { id: slope.id, kind: 'slope' }
  return mesh
}

/**
 * A closed door's swing area as a flat quarter circle on the floor, so it stays visible that the
 * area must be kept free. Red when something stands in it (same check as the 2D plan).
 */
function swingMesh(swing: DoorSwing, conflict: boolean): THREE.Mesh {
  const { hinge, along, inward, radius_cm: r } = swing
  const points = [new THREE.Vector2(hinge.x, hinge.y)]
  for (let step = 0; step <= 24; step++) {
    const angle = step / 24 * Math.PI / 2
    points.push(new THREE.Vector2(hinge.x + (along.x * Math.cos(angle) + inward.x * Math.sin(angle)) * r, hinge.y + (along.y * Math.cos(angle) + inward.y * Math.sin(angle)) * r))
  }
  const geometry = new THREE.ShapeGeometry(new THREE.Shape(points))
  // Shape x, y are plan cm; turn them into the floor plane (x, z) just above the floor.
  geometry.rotateX(Math.PI / 2)
  geometry.scale(M, M, M)
  geometry.translate(0, .004, 0)
  const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color: conflict ? CONFLICT : '#de8c66', side: THREE.DoubleSide, transparent: true, opacity: conflict ? .45 : .28, depthWrite: false }))
  mesh.userData = { id: swing.id, kind: 'swing' }
  return mesh
}

function dispose(group: THREE.Group) {
  group.traverse(object => {
    if (object instanceof THREE.Mesh || object instanceof THREE.LineSegments) {
      object.geometry.dispose()
      ;(object.material as THREE.Material).dispose()
    }
  })
  group.clear()
}

function webglAvailable(): boolean {
  try {
    const canvas = document.createElement('canvas')
    const context = canvas.getContext('webgl2') ?? canvas.getContext('webgl')
    // Release the probe at once: browsers keep only ~16 WebGL contexts and drop the oldest.
    context?.getExtension('WEBGL_lose_context')?.loseContext()
    return Boolean(context)
  } catch {
    return false
  }
}

type View = { renderer: THREE.WebGLRenderer; scene: THREE.Scene; camera: THREE.PerspectiveCamera; controls: OrbitControls; content: THREE.Group; render: () => void; floorAt: (clientX: number, clientY: number) => { x: number; y: number } | null }

/**
 * 3D view of the same RoomDraft as the 2D plan. Clicking a piece selects it in Properties;
 * dragging it moves it across the floor with the same model functions as the 2D plan
 * (moveItem, snapToWalls), so walls, doors and windows snap exactly as they do in 2D.
 */
export default function RoomView3D({ room, saved, selected, onSelect, onPreview, onCommit, onKeyDown, canDrop, onDropAt, canSelect = () => true, canMove = () => true, showAccessSides = false }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const view = useRef<View | null>(null)
  const select = useRef(onSelect)
  const latest = useRef({ room, saved, selected, onPreview, onCommit, canSelect, canMove })
  const [failed, setFailed] = useState(() => !webglAvailable())
  // Doors shown closed. Only the picture changes: the room, its swing areas and checks do not.
  const [closed, setClosed] = useState<ReadonlySet<string>>(() => new Set())
  const toggleDoor = useRef((id: string) => setClosed(current => {
    const next = new Set(current)
    if (!next.delete(id)) next.add(id)
    return next
  }))
  const [w, d] = roomSize(room)
  const size = useRef({ w, d, h: room.ceiling_height_cm })

  useEffect(() => {
    select.current = onSelect
    latest.current = { room, saved, selected, onPreview, onCommit, canSelect, canMove }
  }, [onSelect, room, saved, selected, onPreview, onCommit, canSelect, canMove])

  useEffect(() => {
    const element = host.current
    if (!element) return
    let renderer: THREE.WebGLRenderer
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true })
    } catch {
      // The context can still fail after the check above (e.g. too many open contexts).
      queueMicrotask(() => setFailed(true))
      return
    }
    // 3x phone screens gain little over 2x and cost a lot of GPU time.
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    renderer.setClearColor('#f2f0ec')
    element.appendChild(renderer.domElement)
    // If the GPU drops the context (driver reset, too many tabs), show the 2D fallback message.
    const onContextLost = (event: Event) => {
      event.preventDefault()
      setFailed(true)
    }
    renderer.domElement.addEventListener('webglcontextlost', onContextLost)

    const scene = new THREE.Scene()
    scene.add(new THREE.HemisphereLight('#ffffff', '#b9ab98', 1.6))
    const sun = new THREE.DirectionalLight('#fff6ea', 1.6)
    sun.castShadow = true
    sun.shadow.mapSize.set(2048, 2048)
    Object.assign(sun.shadow.camera, { left: -6, right: 6, top: 6, bottom: -6, far: 30 })
    scene.add(sun, sun.target)
    const content = new THREE.Group()
    scene.add(content)

    const camera = new THREE.PerspectiveCamera(45, 1, .05, 100)
    const controls = new OrbitControls(camera, renderer.domElement)
    controls.maxPolarAngle = Math.PI / 2 - .05
    controls.minDistance = 1
    controls.maxDistance = 25

    const render = () => {
      const toCamera = camera.position.clone().sub(controls.target).normalize()
      const walls = WALL_NORMALS.map(normal => cutawayOpacity(normal.dot(toCamera)))
      for (const object of content.children) {
        const { wall, kind, baseOpacity } = object.userData
        if (!(object instanceof THREE.Mesh) || wall === undefined || kind === 'door') continue
        const opacity = walls[wall]
        object.visible = opacity > 0
        object.userData.cutaway = opacity < 1
        const material = object.material as THREE.MeshStandardMaterial
        material.opacity = opacity * (baseOpacity ?? 1)
        const transparent = opacity < 1 || baseOpacity !== undefined
        if (material.transparent !== transparent) {
          material.transparent = transparent
          material.needsUpdate = true
        }
        material.depthWrite = !transparent
      }
      renderer.render(scene, camera)
    }
    const resize = () => {
      const width = Math.max(1, element.clientWidth), height = Math.max(1, element.clientHeight)
      renderer.setSize(width, height)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
      render()
    }
    controls.addEventListener('change', render)
    const observer = new ResizeObserver(resize)
    observer.observe(element)

    // Press on a piece to select it; drag to move it over the floor. Orbit pauses meanwhile.
    const ray = new THREE.Raycaster()
    let press: { x: number; y: number; pointer: number; door?: string } | null = null
    let drag: Drag | null = null
    /** The piece a click hits, or undefined for floor and walls (see pickHit). */
    const pick = () => pickHit(ray.intersectObjects(content.children).map(hit => ({ hit, visible: hit.object.visible && !hit.object.userData.cutaway, kind: hit.object.userData.kind as string | undefined })))?.hit
    const aim = (event: PointerEvent) => {
      const bounds = renderer.domElement.getBoundingClientRect()
      ray.setFromCamera(new THREE.Vector2((event.clientX - bounds.left) / bounds.width * 2 - 1, -(event.clientY - bounds.top) / bounds.height * 2 + 1), camera)
    }
    const floorPoint = () => {
      const hit = ray.ray.intersectPlane(FLOOR, new THREE.Vector3())
      return hit ? { x: hit.x / M, y: hit.z / M } : null
    }
    // A second finger while dragging is a pinch or an accident: cancel the drag and put the
    // piece back, so only the pointer that started the drag can ever move it.
    const cancelDrag = () => {
      if (drag?.moved) latest.current.onPreview(drag.source)
      if (drag && renderer.domElement.hasPointerCapture(drag.pointer)) renderer.domElement.releasePointerCapture(drag.pointer)
      drag = null
      press = null
      controls.enabled = true
      renderer.domElement.style.cursor = ''
    }
    const onDown = (event: PointerEvent) => {
      if (drag || press) {
        if (press && event.pointerId !== press.pointer) cancelDrag()
        return
      }
      if (event.button !== 0) return
      press = { x: event.clientX, y: event.clientY, pointer: event.pointerId }
      element.focus({ preventScroll: true })
      aim(event)
      const hit = pick()
      if (!hit) return
      const id = hit.object.userData.id as string
      const { room, saved, selected, canSelect, canMove } = latest.current
      // A click (not a drag) on a door opens or closes it; in Plan only once the door is selected.
      if (hit.object.userData.kind === 'door' && room.openings.some(opening => opening.id === id && opening.kind === 'door') && clickTogglesDoor(canSelect(id), id === selected)) press.door = id
      // Continue from an unsaved preview only for the piece already being edited, as in 2D.
      const source = id === selected ? room : saved
      const item = editableRects(source).find(piece => piece.id === id || `${piece.id}_clearance` === id)
      const start = floorPoint()
      const target = item?.id ?? id
      // Pieces this step does not edit (walls and openings in Furnish) clear the selection, as in 2D.
      if (!canSelect(target)) { select.current(''); return }
      select.current(target)
      if (!item || !start || !canMove(target)) return
      drag = { pointer: event.pointerId, id: item.id, source, item, start, moved: false }
      controls.enabled = false
      renderer.domElement.setPointerCapture(event.pointerId)
    }
    const onMove = (event: PointerEvent) => {
      if (!drag || !press || event.pointerId !== drag.pointer) return
      if (!drag.moved && Math.hypot(event.clientX - press.x, event.clientY - press.y) <= DRAG_PX) return
      aim(event)
      const at = floorPoint()
      if (!at) return
      drag.moved = true
      renderer.domElement.style.cursor = 'grabbing'
      const { item, source } = drag
      const snapped = snapToWalls(source, item, item.x_cm + Math.round(at.x - drag.start.x), item.y_cm + Math.round(at.y - drag.start.y), SNAP_CM)
      drag.next = moveItem(source, item.id, snapped.x, snapped.y)
      latest.current.onPreview(drag.next)
    }
    const onUp = (event: PointerEvent) => {
      if (press && event.pointerId !== press.pointer) return
      const clicked = press && Math.hypot(event.clientX - press.x, event.clientY - press.y) <= DRAG_PX
      if (clicked && press?.door) toggleDoor.current(press.door)
      if (drag?.next) latest.current.onCommit(drag.next)
      else if (clicked && !drag) {
        // A click on empty floor or a wall clears the selection, as in 2D.
        aim(event)
        if (!pick()) select.current('')
      }
      drag = null
      press = null
      controls.enabled = true
      renderer.domElement.style.cursor = ''
    }
    renderer.domElement.addEventListener('pointerdown', onDown)
    renderer.domElement.addEventListener('pointermove', onMove)
    renderer.domElement.addEventListener('pointerup', onUp)
    renderer.domElement.addEventListener('pointercancel', cancelDrag)

    /** Where a screen point meets the floor, in plan cm; used for drops from the library. */
    const floorAt = (clientX: number, clientY: number) => {
      aim({ clientX, clientY } as PointerEvent)
      return floorPoint()
    }

    view.current = { renderer, scene, camera, controls, content, render, floorAt }
    resetCamera()
    resize()
    return () => {
      observer.disconnect()
      controls.dispose()
      dispose(content)
      renderer.domElement.removeEventListener('webglcontextlost', onContextLost)
      // Free the GPU context now instead of waiting for garbage collection, so switching
      // 2D/3D repeatedly never hits the browser's context limit.
      renderer.forceContextLoss()
      renderer.dispose()
      renderer.domElement.remove()
      view.current = null
    }
  }, [failed])

  /** Look into the room from above the bottom-right corner, like a dollhouse. */
  function resetCamera(top = false) {
    const current = view.current
    if (!current) return
    const { w, d, h } = size.current
    const span = Math.max(w, d) * M
    current.controls.target.set(w / 2 * M, top ? 0 : h * .3 * M, d / 2 * M)
    if (top) current.camera.position.set(w / 2 * M, span * 2.1, d / 2 * M + .001)
    else current.camera.position.set(w * M + span * .55, span * 1.15, d * M + span * .8)
    current.controls.update()
    current.render()
  }

  // Rebuild the scene at most once per animation frame: a drag sends a preview per pointer
  // move, and rebuilding meshes and shadows for each one stutters on laptops and phones.
  useEffect(() => {
    const frame = requestAnimationFrame(() => {
      const current = view.current
      if (!current) return
      size.current = { w, d, h: room.ceiling_height_cm }
      const conflicts = conflictIds(room)
      dispose(current.content)
      for (const swing of doorSwings(room)) if (closed.has(swing.id)) current.content.add(swingMesh(swing, conflicts.has(swing.id)))
      for (const solid of roomSolids(room, closed)) {
        const id = solid.id.replace(/_clearance$/, '')
        const state = conflicts.has(id) ? 'conflict' : id === selected ? 'selected' : 'normal'
        current.content.add(boxMesh(solid, state))
      }
      const access = showAccessSides ? accessMarkers3d(room, selected) : undefined
      if (access) current.content.add(access)
      for (const slope of roomSlopes(room)) current.content.add(slopeMesh(slope, w, d))
      const sun = current.scene.children.find(child => child instanceof THREE.DirectionalLight) as THREE.DirectionalLight
      sun.position.set(w * M * .2, 6, -2)
      sun.target.position.set(w / 2 * M, 0, d / 2 * M)
      current.render()
    })
    return () => cancelAnimationFrame(frame)
  }, [room, selected, w, d, failed, closed, showAccessSides])

  const doors = room.openings.filter(opening => opening.kind === 'door').map(opening => opening.id)
  const allClosed = doors.length > 0 && doors.every(id => closed.has(id))

  if (failed) return <p className="view-3d-fallback" role="status">The 3D view needs WebGL, which is turned off or was reset in this browser. The 2D plan shows the same room.</p>

  return <div className="view-3d">
    <div ref={host} className="view-3d-canvas" role="application" aria-roledescription="3D room view" tabIndex={0}
      aria-label={`3D view of the room: ${w} by ${d} cm, ceiling ${room.ceiling_height_cm} cm, ${room.owned_items.length} pieces of furniture. Drag a piece to move it, click a door (in Plan: a selected door) to open or close it, drag empty space to orbit, scroll to zoom. With a piece selected, arrow keys move it and Delete removes it.`}
      onKeyDown={onKeyDown}
      onDragOver={event => {
        if (!canDrop(event.dataTransfer)) return
        event.preventDefault()
        event.dataTransfer.dropEffect = 'copy'
      }}
      onDrop={event => {
        event.preventDefault()
        // A drop above the horizon misses the floor; ignore it rather than guess a spot.
        const point = view.current?.floorAt(event.clientX, event.clientY)
        if (point && canDrop(event.dataTransfer)) onDropAt(event.dataTransfer, point)
      }} />
    <div className="view-3d-actions">
      <button type="button" className="secondary" onClick={() => resetCamera()}>Corner view</button>
      <button type="button" className="secondary" onClick={() => resetCamera(true)}>Top view</button>
      {doors.length > 0 && <button type="button" className="secondary"
        onClick={() => setClosed(allClosed ? new Set() : new Set(doors))}>{allClosed ? 'Open doors' : 'Close doors'}</button>}
    </div>
  </div>
}

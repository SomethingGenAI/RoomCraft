import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { roomSize } from '../model/room'
import type { RoomDraft } from '../model/room'
import { roomSlopes, roomSolids } from '../model/scene3d'
import type { Slope, Solid } from '../model/scene3d'

type Props = { room: RoomDraft; selected?: string; onSelect: (id: string) => void }

/** Plan cm (x right, y down, z up) to three.js metres (x right, y up, z towards the viewer). */
const M = .01
/** Outward normal of each wall in three.js axes, for cutting away walls between camera and room. */
const WALL_NORMALS = [new THREE.Vector3(0, 0, -1), new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0)]
const SELECTABLE = new Set<Solid['kind']>(['door', 'glass', 'sill', 'obstacle', 'reserved', 'furniture'])

function boxMesh(solid: Solid, selected: boolean): THREE.Mesh {
  const size = [solid.x1 - solid.x0, solid.z1 - solid.z0, solid.y1 - solid.y0].map(v => Math.max(v, .1) * M)
  const material = new THREE.MeshStandardMaterial({
    color: new THREE.Color(`rgb(${solid.colour.join(',')})`), roughness: solid.kind === 'glass' ? .1 : .85,
    transparent: solid.opacity !== undefined, opacity: solid.opacity ?? 1, depthWrite: solid.opacity === undefined,
    emissive: selected ? new THREE.Color('#c0602d') : new THREE.Color(0), emissiveIntensity: selected ? .45 : 0,
  })
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(size[0], size[1], size[2]), material)
  mesh.position.set((solid.x0 + solid.x1) / 2 * M, (solid.z0 + solid.z1) / 2 * M, (solid.y0 + solid.y1) / 2 * M)
  mesh.castShadow = solid.kind !== 'reserved' && solid.kind !== 'glass' && solid.kind !== 'floor'
  mesh.receiveShadow = true
  mesh.userData = { id: solid.id, kind: solid.kind, wall: solid.wall }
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

function dispose(group: THREE.Group) {
  group.traverse(object => {
    if (object instanceof THREE.Mesh) {
      object.geometry.dispose()
      ;(object.material as THREE.Material).dispose()
    }
  })
  group.clear()
}

function webglAvailable(): boolean {
  try {
    const canvas = document.createElement('canvas')
    return Boolean(canvas.getContext('webgl2') ?? canvas.getContext('webgl'))
  } catch {
    return false
  }
}

type View = { renderer: THREE.WebGLRenderer; scene: THREE.Scene; camera: THREE.PerspectiveCamera; controls: OrbitControls; content: THREE.Group; render: () => void }

/**
 * Read-only 3D view of the same RoomDraft as the 2D plan. Edits still happen in 2D and in
 * Properties; clicking a piece here selects it there.
 */
export default function RoomView3D({ room, selected, onSelect }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const view = useRef<View | null>(null)
  const select = useRef(onSelect)
  const [failed, setFailed] = useState(() => !webglAvailable())
  const [w, d] = roomSize(room)
  const size = useRef({ w, d, h: room.ceiling_height_cm })

  useEffect(() => { select.current = onSelect }, [onSelect])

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
    renderer.setPixelRatio(window.devicePixelRatio || 1)
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    renderer.setClearColor('#f2f0ec')
    element.appendChild(renderer.domElement)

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
      // Dollhouse cutaway: hide every wall piece whose outside faces the camera.
      const toCamera = camera.position.clone().sub(controls.target)
      content.traverse(object => {
        const wall = object.userData.wall as number | undefined
        if (wall !== undefined && object.userData.kind !== 'door') object.visible = WALL_NORMALS[wall].dot(toCamera) <= 0
      })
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

    // A click (not a drag) selects the piece under the pointer.
    let down: { x: number; y: number } | null = null
    const ray = new THREE.Raycaster()
    const onDown = (event: PointerEvent) => { down = { x: event.clientX, y: event.clientY } }
    const onUp = (event: PointerEvent) => {
      if (!down || Math.hypot(event.clientX - down.x, event.clientY - down.y) > 4) return
      const bounds = renderer.domElement.getBoundingClientRect()
      ray.setFromCamera(new THREE.Vector2((event.clientX - bounds.left) / bounds.width * 2 - 1, -(event.clientY - bounds.top) / bounds.height * 2 + 1), camera)
      const hit = ray.intersectObjects(content.children).find(item => item.object.visible && SELECTABLE.has(item.object.userData.kind))
      if (hit) select.current(hit.object.userData.id as string)
    }
    renderer.domElement.addEventListener('pointerdown', onDown)
    renderer.domElement.addEventListener('pointerup', onUp)

    view.current = { renderer, scene, camera, controls, content, render }
    resetCamera()
    resize()
    return () => {
      observer.disconnect()
      controls.dispose()
      dispose(content)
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

  useEffect(() => {
    const current = view.current
    if (!current) return
    size.current = { w, d, h: room.ceiling_height_cm }
    dispose(current.content)
    for (const solid of roomSolids(room)) current.content.add(boxMesh(solid, solid.id === selected || solid.id === `${selected}_clearance`))
    for (const slope of roomSlopes(room)) current.content.add(slopeMesh(slope, w, d))
    const sun = current.scene.children.find(child => child instanceof THREE.DirectionalLight) as THREE.DirectionalLight
    sun.position.set(w * M * .2, 6, -2)
    sun.target.position.set(w / 2 * M, 0, d / 2 * M)
    current.render()
  }, [room, selected, w, d])

  if (failed) return <p className="view-3d-fallback" role="status">The 3D view needs WebGL, which this browser has turned off. The 2D plan shows the same room.</p>

  return <div className="view-3d">
    <div ref={host} className="view-3d-canvas" role="img"
      aria-label={`3D view of the room: ${w} by ${d} cm, ceiling ${room.ceiling_height_cm} cm, ${room.owned_items.length} pieces of furniture. Drag to orbit, scroll to zoom, click a piece to select it.`} />
    <div className="view-3d-actions">
      <button type="button" className="secondary" onClick={() => resetCamera()}>Corner view</button>
      <button type="button" className="secondary" onClick={() => resetCamera(true)}>Top view</button>
    </div>
  </div>
}

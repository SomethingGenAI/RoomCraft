import type { PlanFinish } from '../../../schema/ts/roomcraft'
import { planColours, type DrawingProduct } from './finishes'

type Paint = ReturnType<typeof planColours>

function Chair({ title, paint }: { title: string; paint: Paint }) {
  const { frame, surface, wood } = paint
  const shell = /GRÖNSTA|ODGER|SKÅLSTA|TOSSBERG|NORDMANSSKÄR/i.test(title)
  const arms = /armrests|TOSSBERG/i.test(title)
  const paddedBack = /KÄTTIL|BERGMUND|KRYLBO|upholstered|Remmarn/i.test(title)
  const bow = /LISABO|SKOGSTA|RÖNNINGE|YNGVAR/i.test(title)
  const back = bow ? 'M8 21Q50 -6 92 21' : 'M9 13Q50 5 91 13'
  const seat = shell
    ? 'M4 37Q3 3 28 2H72Q97 3 96 37L99 72Q100 98 77 98H23Q0 98 1 72Z'
    : 'M8 43Q8 30 25 29H75Q92 30 92 43L98 82Q99 98 84 98H16Q1 98 2 82Z'
  const weave = paddedBack || /Tallmyra|Tibbleby|Knisa|Gunnared|Kilanda|Fridtuna|Tonerud|Letafors|SKANSNÄS/i.test(title)
  return <>
    <path d="M12 13L17 54M88 13L83 54" stroke="#38261666" strokeWidth="10"/>
    <path d="M12 13L17 54M88 13L83 54" stroke={frame} strokeWidth="8"/>
    <path d={seat} fill={surface} stroke="#37261470" strokeWidth="1.7"/>
    {wood && <path d={seat} fill="url(#woodgrain)"/>}
    {weave && <path d={seat} fill="url(#weave)"/>}
    <path d={seat} fill="url(#sheen)" opacity={shell || weave ? '1' : '.46'}/>
    {shell ? <>
      <path d="M9 45Q7 19 24 16Q50 10 76 16Q93 19 91 45" stroke="#24180d33" fill="none" strokeWidth="5"/>
      <path d="M11 21Q19 -4 50 0Q81 -4 89 21" transform="translate(0 6)" fill="none" stroke="#fff5" strokeWidth="2"/>
      <path d="M9 90l6 6M91 90l-6 6" stroke={frame} strokeLinecap="round" strokeWidth="6"/>
      {arms && <path d="M6 38v31M94 38v31" stroke={surface} strokeWidth="10" strokeLinecap="round"/>}
    </> : <g fill="none" strokeLinecap="round">
      <path d={back} stroke="#41281577" strokeWidth={paddedBack ? 18 : 13}/>
      <path d={back} stroke={paddedBack ? surface : frame} strokeWidth={paddedBack ? 15 : 10}/>
      <path d={back} transform="translate(0 -3)" stroke="#fff6" strokeWidth="2"/>
      {paddedBack && <path d="M10 92h9m62 0h9" stroke={frame} strokeWidth="6"/>}
    </g>}
  </>
}

function Lounge({ kind, title, paint }: {kind: string; title: string; paint: Paint}) {
  const { frame, surface } = paint
  const small = kind === 'pouf' || kind === 'footstool'
  const bentwood = /POÄNG|ÅRSUNDA/i.test(title)
  const exposed = bentwood || /EKENÄSET/i.test(title)
  const wing = /wing chair/i.test(title)
  const sofa = kind === 'sofa'
  const fabric = /multicolour/i.test(title) ? 'url(#fleck)' : /grimsmåla/i.test(title) ? 'url(#stripe)' : 'url(#weave)'
  if (kind === 'pouf') return <>
    <circle cx="50" cy="50" r="48" stroke={frame} strokeWidth="3" fill={surface}/>
    <circle cx="50" cy="50" r="46" fill={fabric}/>
    <circle cx="50" cy="50" r="46" fill="url(#sheen)"/>
  </>
  return <>
    <rect x="1" y="1" width="98" height="98" rx={wing ? 22 : 11} fill={exposed ? frame : surface} stroke="#35271f75"/>
    <rect x="2" y="2" width="96" height="96" rx="11" fill="url(#sheen)"/>
    <rect x={small ? 5 : 11} y="4" width={small ? 90 : 78} height="92" rx="8" fill={surface} stroke="#30201066"/>
    <rect x={small ? 5 : 11} y="4" width={small ? 90 : 78} height="92" rx="8" fill={fabric}/>
    <rect x={small ? 5 : 11} y="4" width={small ? 90 : 78} height="92" rx="8" fill="url(#sheen)"/>
    {!small && <>
      <rect x={exposed ? 11 : 6} y="4" width={exposed ? 78 : 88} height="27" rx="7" fill={surface} stroke="#30201077"/>
      <rect x={exposed ? 11 : 6} y="4" width={exposed ? 78 : 88} height="27" rx="7" fill="url(#sheen)"/>
      {bentwood && <path d="M14 43h72M14 57h72M14 71h72M14 85h72" stroke="#20150c2b"/>}
      {sofa && <path d="M50 5v90" stroke="#35292066"/>}
      <path d="M6 31v51m88-51v51" stroke={exposed ? frame : surface} strokeWidth={exposed ? 5 : 8} strokeLinecap="round"/>
      <path d="M5 31v51m88-51v51" stroke="#fff4" strokeWidth="1.5" strokeLinecap="round"/>
      {sofa && frame !== surface && <path d="M6 96h7m74 0h7" stroke={frame} strokeWidth="5"/>}
    </>}
  </>
}

// Bedding is a neutral drawing cue. Only the frame and headboard depict the product.
function Bed({ width, paint }: { width: number; paint: Paint }) {
  const double = width >= 135
  return <>
    <rect x="1" y="1" width="98" height="98" rx="3" fill={paint.frame} stroke="#57422d77"/>
    <rect x="1" y="1" width="98" height="6" rx="2" fill={paint.surface} stroke="#30201055"/>
    {paint.wood && <rect x="1" y="1" width="98" height="98" rx="3" fill="url(#woodgrain)"/>}
    <rect x="5" y="7" width="90" height="88" rx="4" fill="#eae6df" stroke="#32221940"/>
    {(double ? [9,52] : [15]).map(x => <rect key={x} x={x} y="9" width={double ? 39 : 70} height="15" rx="4" fill="url(#pillow)" stroke="#d1cbc2"/>)}
    <rect x="5" y="26" width="90" height="68" rx="3" fill="url(#quilt)"/>
    <path d="M8 31v60h84V31" stroke="#fff9" fill="none" strokeDasharray="1 1" strokeWidth=".6"/>
    <path d="M6 28h88" stroke="url(#pillow)" strokeWidth="6"/>
    <path d="M5 75h90" stroke="#a3a99f" strokeWidth="15"/>
    <path d="M5 70h90M5 80h90" stroke="#f4f3ecc9" strokeWidth=".7"/>
    <path d="M5 67.5h90v15H5z" fill="url(#sheen)"/>
  </>
}

function Lamp({ frame, surface }: PlanFinish) {
  return <>
    <circle cx="50" cy="50" r="48" stroke="#35271f88" strokeWidth="2" fill={surface}/>
    <circle cx="50" cy="50" r="43" fill="url(#sheen)" stroke="#fff6" strokeWidth="2"/>
    <circle cx="50" cy="50" r="34" fill={surface} stroke={frame} strokeWidth="4"/>
    <path d="M50 15v35L21 68m29-18 29 18" stroke={frame} strokeWidth="3" fill="none"/>
    <circle cx="50" cy="50" r="12" fill="#fff9db" stroke={frame} strokeWidth="5"/>
  </>
}

function Rack({ stand, frame }: { stand: boolean; frame: string }) {
  const shape = stand ? 'M50 6V94M12 28L88 72M12 72L88 28' : 'M8 5V95M92 5V95M8 50H92'
  return <g strokeLinecap="round" fill="none">
    <path d={shape} stroke="#3a302a88" strokeWidth={stand ? 11 : 8}/>
    <path d={shape} stroke={frame} strokeWidth={stand ? 8 : 5}/>
    {stand && <circle cx="50" cy="50" r="13" fill={frame} stroke="#30201055"/>}
    <path d={shape} stroke="#fff5"/>
  </g>
}

function Table({ product, paint }: { product: DrawingProduct; paint: Paint }) {
  const { facts, title } = product
  const { surface, frame, wood, glass } = paint
  // Only the visual changes. The solver still uses the entire rectangular footprint.
  const diameter = facts.width_cm === facts.depth_cm &&
    /\s\d+\s*cm$/i.test(title) && !/\d\s*[x×]\s*\d/i.test(title)
  const oval = facts.category !== 'desk' &&
    (diameter || /Ø\s*\d|\b(round|oval)\b|^(ÖRTRÄSK|VALNÄS|STOCKHOLM|TAPS|UGGLERUM|LUNDEBORG)/i.test(title))
  const texture = wood ? 'url(#woodgrain)' : glass ? 'url(#glass)' : 'none'
  if (oval) return <>
    <circle cx="50" cy="50" r="48" stroke="#38271988" strokeWidth="2" fill={frame}/>
    <circle cx="50" cy="50" r="44" stroke="#ffffff85" strokeWidth="1.5" fill={surface}/>
    <circle cx="50" cy="50" r="44" fill={texture}/>
    <circle cx="50" cy="50" r="47" fill="url(#sheen)" opacity=".55"/>
  </>
  return <>
    <rect x="1" y="1" width="98" height="96" rx="3" fill={surface} stroke="#48321e77"/>
    <rect x="1" y="1" width="98" height="96" rx="3" fill={texture}/>
    <rect x="2" y="2" width="96" height="94" rx="2" fill="url(#sheen)" opacity=".45"/>
    <path d="M3 96h94" stroke={frame} strokeWidth="5"/>
    <path d="M3 98h94M3 95h94" fill="none" stroke="#38251466" strokeWidth="1"/>
    <path d="M2 93h96M3 4h94" fill="none" stroke="#fff6" strokeWidth="1.5"/>
    {frame !== surface && <path d="M5 93h8m74 0h8" stroke={frame} strokeWidth="6"/>}
    {/HOLMERUD|SOLLERUP/i.test(title) && <path d="M69 2v92" stroke="#462f1966" strokeWidth="2"/>}
  </>
}

function Storage({ product, paint }: { product: DrawingProduct; paint: Paint }) {
  const { category: kind, width_cm } = product.facts
  const { frame, surface, wood } = paint
  const sliding = /sliding door/i.test(product.title)
  const drawers = kind === 'chest_of_drawers'
  const slatted = kind === 'shoe_rack' || /MUSKAN|STOREDAMM/i.test(product.title)
  return <>
    <rect x="1" y="1" width="98" height="98" rx="3" fill={frame} stroke="#57422d77"/>
    <rect x="2" y="2" width="96" height="88" rx="2" fill={surface}/>
    {wood && <rect x="2" y="2" width="96" height="88" fill="url(#woodgrain)"/>}
    <rect x="2" y="2" width="96" height="88" rx="3" fill="url(#sheen)" opacity=".56"/>
    {slatted ? <path d="M5 20h90M5 38h90M5 56h90M5 74h90" stroke="#26190552" strokeWidth="4"/>
      : kind === 'storage_trolley' ? <rect x="6" y="8" width="88" height="84" rx="5" stroke="#33221466" strokeWidth="3" fill="url(#sheen)"/>
      : sliding ? <path d="M3 86h51M46 94h51" stroke="#4128157a" strokeWidth="3"/>
      : drawers ? <>
        <path d="M3 89h94" stroke="#30201077" strokeWidth="2"/>
        <path d={width_cm > 120 ? 'M21 94h8m42 0h8' : 'M43 94h14'} stroke="#493a2eaa" strokeWidth="4" strokeLinecap="round"/>
      </> : <path d="M2 91h96" stroke="#493a2e66" strokeWidth="2"/>}
    <path d="M3 96h94" stroke="#fff6" strokeWidth="1.5"/>
  </>
}

function Stool({ title, paint }: {title: string; paint: Paint}) {
  const shape = /KYRRE/i.test(title) ? 'M36 8Q50 0 64 8Q80 23 95 69Q100 88 83 92Q50 98 17 92Q0 88 5 69Q20 23 36 8Z'
    : /KONSTRUNDA/i.test(title) ? 'M4 5L96 5L5 96Z'
    : /PERJOHAN/i.test(title) ? 'M2 3h96v94H2Z' : 'M50 2a48 48 0 1 1 0 96a48 48 0 1 1 0-96Z'
  return <>
    <path d={shape} stroke="#39281e77" strokeWidth="2" fill={paint.frame}/>
    <path d={shape} transform="translate(5 5) scale(.9)" fill={paint.surface}/>
    <path d={shape} fill={paint.wood ? 'url(#woodgrain)' : 'url(#sheen)'}/>
  </>
}

function Piece({ product }: { product: DrawingProduct }) {
  const { category: kind, width_cm } = product.facts
  const paint = planColours(product)
  const title = [product.title, product.colour_label].join(' ')
  switch (paint.shape) {
    case 'floor_lamp': return <Lamp {...paint}/>
    case 'chair': return <Chair title={title} paint={paint}/>
    case 'stool': return <Stool title={title} paint={paint}/>
    case 'lounge': return <Lounge kind={kind} title={title} paint={paint}/>
    case 'rack': return <Rack stand={kind === 'coat_rack'} frame={paint.frame}/>
    case 'bed': return <Bed width={width_cm} paint={paint}/>
    case 'table': return <Table product={product} paint={paint}/>
    case 'storage': return <Storage product={product} paint={paint}/>
    default: return <rect x="1" y="1" width="98" height="98" rx="3" fill={paint.surface} stroke="#57422d99"/>
  }
}

/** Original top views. Only the catalogue supplies the footprint, in centimetres. */
export function Artwork({ product }: { product: DrawingProduct }) {
  return <svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden>
    <rect width="100" height="100" fill="transparent"/>
    <Piece product={product}/>
  </svg>
}

export function Materials() {
  return <defs>
    <linearGradient id="sheen" x2="0" y2="1"><stop stopColor="#0002"/><stop offset=".25" stopColor="#fff3"/><stop offset="1" stopColor="#0002"/></linearGradient>
    <pattern id="woodgrain" width="100" height="13" patternUnits="userSpaceOnUse">
      <path d="M0 1q30 4 55 0T100 1M0 9h100" stroke="#402a171f" fill="none"/>
      <path d="M0 5h100" stroke="#ffffff21"/>
    </pattern>
    <pattern id="weave" width="5" height="5" patternUnits="userSpaceOnUse">
      <path d="M0 2h5" stroke="#251f1611"/><path d="M1 0v5" stroke="#ffffff1d"/>
    </pattern>
    <pattern id="fleck" width="12" height="15" patternUnits="userSpaceOnUse">
      <circle cx="3" cy="4" r="2" fill="#efcf90"/><circle cx="9" cy="10" r="2.5" fill="#4a332d"/>
    </pattern>
    <pattern id="stripe" width="6" height="8" patternUnits="userSpaceOnUse">
      <path d="M2 0v8" stroke="#d4c6a9" strokeWidth="2"/>
    </pattern>
    <linearGradient id="glass" x2="1" y2=".3">
      <stop stopColor="#fff0"/><stop offset=".44" stopColor="#fff2"/><stop offset=".45" stopColor="#ffffffbb"/>
      <stop offset=".6" stopColor="#fff9"/><stop offset=".61" stopColor="#fff2"/>
    </linearGradient>
    <linearGradient id="pillow" x2="0" y2="1"><stop stopColor="#fff"/><stop offset="1" stopColor="#ddd8cf"/></linearGradient>
    <linearGradient id="quilt" x2="0" y2="1"><stop stopColor="#cbc5ba"/><stop offset=".4" stopColor="#f4efe6"/><stop offset="1" stopColor="#d9d4ca"/></linearGradient>
  </defs>
}

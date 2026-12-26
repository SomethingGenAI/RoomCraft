import type { CatalogueProductView as Product } from '../../../schema/ts/roomcraft'

/** Top-down catalogue illustrations. Footprints come from the catalogue geometry. */
export function Artwork({ product }: { product: Product }) {
  const kind = product.facts.category
  const label = product.colour_label || ''
  // Desk combinations list the top first. In plan view a black leg set
  // should not turn a white or light oak work surface black.
  const finish = kind === 'desk' ? label.split('/')[0] : label
  const tone = /\bred\b|aubergine/i.test(finish) ? '#944c42' : /green/i.test(finish) ? '#778974'
    : /blue/i.test(finish) ? '#57728b' : /orange/i.test(finish) ? '#bb633b' : null
  const timber = tone ?? (/black|charcoal/i.test(finish) ? '#383532' : /dark gr[ae]y/i.test(finish) ? '#525253'
    : /dark|walnut/i.test(finish) ? '#825736' : /ash|birch/i.test(finish) ? '#dfc296'
    : /white stained/i.test(finish) ? '#decbb0' : /white/i.test(finish) ? '#f8f6f1'
    : /grey|gray/i.test(finish) ? '#918c84' : '#cda278')
  const textile = tone ?? (/beige|white/i.test(finish) ? '#e2d7c6' : /black|dark/i.test(finish) ? '#504d49' : '#9a9791')
  // Some table titles list a diameter as “90 cm” without the Ø. Only the
  // illustration changes. The solver still uses the full bounding square.
  const diameter = (kind === 'coffee_table' || kind === 'side_table') &&
    product.facts.width_cm === product.facts.depth_cm &&
    /\s\d+\s*cm$/i.test(product.title) && !/\d\s*[x×]\s*\d/i.test(product.title)
  const round = diameter || /Ø\s*\d|\bround\b/i.test(product.title)
  const upholstered = /Tibbleby|Tonerud|upholstered|BERGMUND|KÄTTIL/i.test(product.title)
  const double = product.facts.width_cm >= 135
  return <svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden>
    <rect width="100" height="100" fill="transparent"/>
    {kind === 'floor_lamp' ? <>
      <circle cx="50" cy="50" r="48" fill={timber}/>
      <circle cx="50" cy="50" r="42" fill="url(#pillow)"/>
      <circle cx="50" cy="50" r="12" fill="#fff9db"/>
    </> : kind === 'chair' ? <>
      <path d="M13 16v22m74-22v22" stroke={timber} strokeWidth="8"/>
      <path d="M9 33Q50 20 91 33L98 85Q98 98 88 98H12Q2 98 2 85Z"
        fill={upholstered ? textile : timber} stroke="#37261470" strokeWidth="2"/>
      <rect x="12" y="36" width="76" height="56" rx="13" fill={upholstered ? 'url(#sheen)' : 'url(#woodgrain)'}/>
      <path d="M7 21Q50 -6 93 21" stroke="#41281572" fill="none" strokeWidth="14" strokeLinecap="round"/>
      <path d="M7 20Q50 -7 93 20" stroke={upholstered ? textile : timber} fill="none" strokeWidth="11" strokeLinecap="round"/>
      <path d="M9 17Q50 -9 91 17" stroke="#fff6" fill="none" strokeWidth="2"/>
    </> : ['sofa','armchair','pouf','footstool'].includes(kind) ? <>
      <rect x="1" y="1" width="98" height="98" rx="11" fill={textile} stroke="#44332955"/>
      <rect x="2" y="2" width="96" height="96" rx="11" fill="url(#sheen)"/>
      {(kind==='sofa'||kind==='armchair') && <>
        <rect x="11" y="5" width="78" height="91" rx="8" fill={textile} stroke="#30201066"/>
        <rect x="11" y="5" width="78" height="91" rx="8" fill="url(#sheen)"/>
        <rect x="6" y="5" width="88" height="27" rx="7" fill={textile} stroke="#30201055"/>
        <rect x="6" y="5" width="88" height="27" rx="7" fill="url(#sheen)"/>
        {kind==='sofa'&&<path d="M50 5v91" stroke="#44332977"/>}
      </>}
    </> : kind==='clothes_rail' || kind==='coat_rack' ? <>
      <path d="M8 3V97M92 3V97M8 50H92" stroke="#3a302a66" strokeWidth="7" strokeLinecap="round"/>
      <path d="M8 3V97M92 3V97M8 50H92" stroke={timber} strokeWidth="5" strokeLinecap="round"/>
      <path d="M9 48H91" stroke="#fff7"/>
    </> : round ? <>
      <circle cx="50" cy="50" r="48" stroke="#473c3277" strokeWidth="2" fill={timber}/>
      <circle cx="50" cy="50" r="46" stroke="#fff5" strokeWidth="1.5" fill="url(#woodgrain)"/>
      <circle cx="50" cy="50" r="48" fill="url(#sheen)" opacity=".55"/>
    </> : <>
      <rect x="1" y="1" width="98" height="98" rx="3" fill={timber} stroke="#57422d55"/>
      <rect x="1" y="1" width="98" height="98" rx="3" fill="url(#woodgrain)"/>
      {kind === 'bed' ? <>
        <rect x="4" y="5" width="92" height="91" rx="5" fill="#f3efe7"/>
        {(double?[7,52]:[14]).map(x => <rect key={x} x={x} y="7" width={double?41:72} height="16" rx="4" fill="url(#pillow)" stroke="#d6cdc2"/>)}
        <rect x="3" y="26" width="94" height="69" rx="3" fill="url(#quilt)"/>
        <path d="M5 31v61h90V31" stroke="#ffffff69" fill="none" strokeDasharray="1 1" strokeWidth=".45"/>
        <path d="M4 28h92" stroke="url(#pillow)" strokeWidth="6"/>
        <path d="M3 76h94" stroke="#e1cfb4" strokeWidth="15"/>
        <path d="M3 71h94M3 81h94" stroke="#af9270" strokeWidth=".7"/>
        <path d="M3 68h94v16H3z" fill="url(#sheen)"/>
      </> : kind==='desk' || kind==='side_table' || kind==='coffee_table' ? <>
        <rect x="2" y="2" width="96" height="96" rx="2" fill="url(#sheen)" opacity=".32"/>
        <path d="M2 96h96M3 4h94" fill="none" stroke="#fff6" strokeWidth="1.5"/>
        <path d="M3 98h94" stroke="#41281555" strokeWidth="2"/>
      </> : ['shelf','shoe_rack','open_storage_table'].includes(kind) ? <>
        <rect x="2" y="5" width="96" height="87" fill="url(#sheen)" stroke="#59443233"/>
        <path d="M2 91h96" stroke="#493a2e77" strokeWidth="2"/>
        <path d="M3 96h94" stroke="#fff8" strokeWidth="2"/>
      </> : <>
        <path d="M4 89h92M50 89v9" stroke="#493a2e66" strokeWidth="2"/>
        <path d="M42 92h5m6 0h5" stroke="#564d41" strokeWidth="4"/>
      </>}
    </>}
  </svg>
}

export function Materials() {
  return <defs>
    <linearGradient id="sheen" x2="0" y2="1"><stop stopColor="#0002"/><stop offset=".25" stopColor="#fff3"/><stop offset="1" stopColor="#0002"/></linearGradient>
    <pattern id="woodgrain" width="100" height="13" patternUnits="userSpaceOnUse">
      <path d="M0 1q30 4 55 0T100 1M0 9h100" stroke="#402a171f" fill="none"/>
      <path d="M0 5h100" stroke="#ffffff17"/>
    </pattern>
    <linearGradient id="pillow" x2="0" y2="1"><stop stopColor="#fff"/><stop offset="1" stopColor="#ddd8cf"/></linearGradient>
    <linearGradient id="quilt" x2="0" y2="1"><stop stopColor="#63798b"/><stop offset=".6" stopColor="#8194a5"/><stop offset="1" stopColor="#4a6074"/></linearGradient>
  </defs>
}

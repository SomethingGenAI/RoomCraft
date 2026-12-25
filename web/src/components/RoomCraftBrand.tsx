import type { ComponentPropsWithoutRef } from 'react'

/** Both editors use the same floor-plan mark and wordmark. */
export function RoomCraftBrand(props: Pick<ComponentPropsWithoutRef<'a'>, 'href' | 'onClick' | 'target' | 'rel' | 'title'>) {
  return (
    <a className="brand" {...props}>
      <span className="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
          <rect x="3" y="3" width="18" height="18" rx="1" />
          <path d="M10 3v18m0-10h11m-5 0v5" />
        </svg>
      </span>
      RoomCraft
    </a>
  )
}

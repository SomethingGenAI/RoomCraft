import { useSyncExternalStore } from 'react'
import type { Alignment } from './alignment'

/**
 * Photo alignments for this browser tab, keyed by the photo's File object. Like the photos
 * themselves they live in memory only and disappear with the photo or a reload.
 */
const alignments = new WeakMap<File, Alignment>()
const listeners = new Set<() => void>()
let version = 0

export function getAlignment(file: File): Alignment | undefined {
  return alignments.get(file)
}

export function setAlignment(file: File, alignment: Alignment | undefined) {
  if (alignment) alignments.set(file, alignment)
  else alignments.delete(file)
  version++
  for (const listener of listeners) listener()
}

/** Re-render when any alignment changes; returns the alignment of `file`. */
export function useAlignment(file: File | undefined): Alignment | undefined {
  useSyncExternalStore(listener => {
    listeners.add(listener)
    return () => listeners.delete(listener)
  }, () => version)
  return file ? alignments.get(file) : undefined
}

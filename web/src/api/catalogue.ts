import { noticeLockedResponse } from './access'
import type { CatalogueView, StyleRecommendationsRequest, StyleRecommendationsResponse } from '../../../schema/ts/roomcraft'

/** Backend validates catalogue facts; the browser sends only user choices and stable IDs. */
async function readResponse<T>(response: Response): Promise<T> {
  noticeLockedResponse(response)
  if (!response.ok) {
    let message = 'Furniture is unavailable. Please try again.'
    try {
      const error = await response.json()
      if (typeof error.detail === 'string') message = error.detail
    } catch { /* Network/proxy errors may have no JSON body. */ }
    throw new Error(message)
  }
  return response.json() as Promise<T>
}

export async function loadCatalogue(signal?: AbortSignal): Promise<CatalogueView> {
  return readResponse(await fetch('/api/catalogue', { signal }))
}

export async function recommendFurniture(
  request: StyleRecommendationsRequest, signal?: AbortSignal,
): Promise<StyleRecommendationsResponse> {
  return readResponse(await fetch('/api/catalogue/recommendations', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request), signal,
  }))
}

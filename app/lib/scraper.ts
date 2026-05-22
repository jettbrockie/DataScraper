import type { Prospect, ScrapeRequest } from './types'

export async function scrapeProspect(request: ScrapeRequest): Promise<Prospect> {
  const response = await fetch('/api/scrape', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })

  if (!response.ok) {
    throw new Error(`Scrape failed: ${response.statusText}`)
  }

  return response.json() as Promise<Prospect>
}

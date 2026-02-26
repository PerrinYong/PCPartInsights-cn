const API_BASE = (process.env.NEXT_PUBLIC_API_BASE ?? "").replace(/\/+$/, "")

function toApiUrl(path: string): string {
  if (/^https?:\/\//.test(path)) {
    return path
  }
  return API_BASE ? `${API_BASE}${path}` : path
}

export async function apiGet<T>(path: string): Promise<T> {
  const resp = await fetch(toApiUrl(path), { cache: "no-store" })
  if (!resp.ok) {
    throw new Error(`API error: ${resp.status}`)
  }
  return (await resp.json()) as T
}

export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  const resp = await fetch(toApiUrl(path), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  })
  if (!resp.ok) {
    throw new Error(`API error: ${resp.status}`)
  }
  return (await resp.json()) as T
}

export type BuildState = {
  build_id: string
  items: Record<string, string>
}

export type CompatibilityResponse = {
  build_id: string
  ok: boolean
  estimated_wattage: number
  issues: Array<{ code: string; message: string }>
}

export type BuildPriceLine = {
  category: string
  product_id: string
  merchant?: string | null
  price?: number | null
  buy_url?: string | null
}

export type BuildPricesResponse = {
  build_id: string
  currency: string
  total: number
  line_items: BuildPriceLine[]
}

export type PartSummary = {
  opendb_id: string
  source_layer: string
  category: string
  name: string
  manufacturer?: string
  series?: string
  variant?: string
}

export type PartDetailResponse = {
  part: PartSummary
  part_numbers: string[]
  path: string
}

export type PriceHistoryPoint = {
  day: string
  min_price: number
  median_price: number
  sample_size: number
}

export type PartPriceHistoryResponse = {
  product_id: string
  days: number
  points: PriceHistoryPoint[]
}

export type MarketArtifactResponse = {
  day: string
  artifact: Record<string, unknown>
}

"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { useParams } from "next/navigation"

import { apiGet, PartDetailResponse, PartPriceHistoryResponse } from "@/lib/api"

type RouteParams = {
  id: string
}

export default function PartDetailPage() {
  const params = useParams<RouteParams>()
  const productId = params.id

  const [detail, setDetail] = useState<PartDetailResponse | null>(null)
  const [history, setHistory] = useState<PartPriceHistoryResponse | null>(null)
  const [error, setError] = useState("")

  useEffect(() => {
    if (!productId) {
      return
    }
    const run = async () => {
      try {
        const [d, h] = await Promise.all([
          apiGet<PartDetailResponse>(`/api/v1/parts/${productId}`),
          apiGet<PartPriceHistoryResponse>(`/api/v1/parts/${productId}/price-history?days=30`)
        ])
        setDetail(d)
        setHistory(h)
      } catch (e) {
        setError(e instanceof Error ? e.message : "failed to load part detail")
      }
    }
    void run()
  }, [productId])

  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>Part Detail</h1>
          <p>Product ID: {productId}</p>
        </div>
      </section>

      <div className="container">
        <section className="card section">
          {error ? <p style={{ color: "#b93a3a" }}>Error: {error}</p> : null}
          {detail ? (
            <>
              <p>
                <strong>{detail.part.name}</strong> ({detail.part.category})
              </p>
              <p>Manufacturer: {detail.part.manufacturer ?? "-"}</p>
              <p>Source Layer: {detail.part.source_layer}</p>
              <p>Part Numbers: {detail.part_numbers.length ? detail.part_numbers.join(", ") : "-"}</p>
            </>
          ) : (
            <p>Loading part detail...</p>
          )}

          <h3 style={{ marginTop: 18 }}>30-day Price History</h3>
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Day</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Min</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Median</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Samples</th>
              </tr>
            </thead>
            <tbody>
              {(history?.points ?? []).map((p) => (
                <tr key={p.day}>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{p.day}</td>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>¥{p.min_price.toFixed(2)}</td>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>¥{p.median_price.toFixed(2)}</td>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{p.sample_size}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {!history || history.points.length === 0 ? <p style={{ marginTop: 10 }}>No price history data yet.</p> : null}

          <div style={{ marginTop: 14 }}>
            <Link className="btn secondary" href="/builder">
              Back to Builder
            </Link>
          </div>
        </section>
      </div>
    </main>
  )
}

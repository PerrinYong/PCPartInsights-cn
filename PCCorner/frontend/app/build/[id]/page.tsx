"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { useParams } from "next/navigation"

import { apiGet, BuildPricesResponse, BuildState, CompatibilityResponse } from "@/lib/api"
import { BUILD_CATEGORIES } from "@/lib/build-categories"

type RouteParams = {
  id: string
}

export default function BuildDetailPage() {
  const params = useParams<RouteParams>()
  const buildId = params.id
  const [build, setBuild] = useState<BuildState | null>(null)
  const [compatibility, setCompatibility] = useState<CompatibilityResponse | null>(null)
  const [prices, setPrices] = useState<BuildPricesResponse | null>(null)
  const [error, setError] = useState("")

  useEffect(() => {
    if (!buildId) {
      return
    }
    const run = async () => {
      try {
        const [b, c, p] = await Promise.all([
          apiGet<BuildState>(`/api/v1/builds/${buildId}`),
          apiGet<CompatibilityResponse>(`/api/v1/builds/${buildId}/compatibility`),
          apiGet<BuildPricesResponse>(`/api/v1/builds/${buildId}/prices`)
        ])
        setBuild(b)
        setCompatibility(c)
        setPrices(p)
      } catch (e) {
        setError(e instanceof Error ? e.message : "failed to load build detail")
      }
    }
    void run()
  }, [buildId])

  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>Build #{buildId || "-"}</h1>
        </div>
      </section>

      <div className="container">
        <section className="card section">
          {error ? <p style={{ color: "#b93a3a" }}>Error: {error}</p> : null}
          <p>
            Compatibility: {compatibility?.ok ? "No known issues" : "Needs review"} | Estimated Wattage: {compatibility?.estimated_wattage ?? "-"}W
          </p>
          <p>Current total: {prices ? `¥${prices.total.toFixed(2)}` : "-"}</p>

          <table style={{ width: "100%", borderCollapse: "collapse", marginTop: 12 }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Category</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Product ID</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {BUILD_CATEGORIES.map((row) => {
                const pid = build?.items[row.apiCategory]
                return (
                  <tr key={row.apiCategory}>
                    <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{row.label}</td>
                    <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{pid ?? "-"}</td>
                    <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>
                      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                        <Link className="btn secondary" href={`/pick/${row.slug}?build_id=${encodeURIComponent(buildId || "")}`}>
                          Replace
                        </Link>
                        {pid ? (
                          <Link className="btn" href={`/part/${pid}`}>
                            Part Detail
                          </Link>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>

          <div style={{ display: "flex", gap: 10 }}>
            <Link className="btn" href={`/build/${buildId}/prices`}>
              Prices by Merchant
            </Link>
            <Link className="btn secondary" href="/builder">
              Back to Builder
            </Link>
          </div>
        </section>
      </div>
    </main>
  )
}

"use client"

import Link from "next/link"
import { useEffect, useState } from "react"
import { useParams } from "next/navigation"

import { apiGet, BuildPricesResponse } from "@/lib/api"

type RouteParams = {
  id: string
}

export default function BuildPricesPage() {
  const params = useParams<RouteParams>()
  const buildId = params.id
  const [data, setData] = useState<BuildPricesResponse | null>(null)
  const [error, setError] = useState("")

  useEffect(() => {
    if (!buildId) {
      return
    }
    const run = async () => {
      try {
        const resp = await apiGet<BuildPricesResponse>(`/api/v1/builds/${buildId}/prices`)
        setData(resp)
      } catch (e) {
        setError(e instanceof Error ? e.message : "failed to load prices")
      }
    }
    void run()
  }, [buildId])

  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>Prices by Merchant</h1>
        </div>
      </section>

      <div className="container">
        <section className="card section">
          <p>Build ID: {buildId || "-"}</p>
          {error ? <p style={{ color: "#b93a3a" }}>Error: {error}</p> : null}
          {data ? <p>Total: ¥{data.total.toFixed(2)}</p> : <p>Loading latest merchant prices...</p>}
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Component</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Merchant</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Price</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Where</th>
              </tr>
            </thead>
            <tbody>
              {(data?.line_items ?? []).map((item) => (
                <tr key={`${item.category}-${item.product_id}`}>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{item.category}</td>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{item.merchant ?? "-"}</td>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>
                    {typeof item.price === "number" ? `¥${item.price.toFixed(2)}` : "-"}
                  </td>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>
                    {item.buy_url ? (
                      <a href={item.buy_url} target="_blank" rel="noreferrer">
                        Open JD Link
                      </a>
                    ) : (
                      "-"
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <div style={{ marginTop: 14 }}>
            <Link className="btn secondary" href={`/build/${buildId}`}>
              Back to Build
            </Link>
          </div>
        </section>
      </div>
    </main>
  )
}

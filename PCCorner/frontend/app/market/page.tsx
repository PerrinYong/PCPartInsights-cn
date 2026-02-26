"use client"

import { useEffect, useState } from "react"

import { apiGet, MarketArtifactResponse } from "@/lib/api"

export default function MarketPage() {
  const [report, setReport] = useState<Record<string, unknown> | null>(null)
  const [mapping, setMapping] = useState<Record<string, unknown> | null>(null)
  const [review, setReview] = useState<Record<string, unknown> | null>(null)
  const [error, setError] = useState("")

  useEffect(() => {
    const run = async () => {
      try {
        const [r, m, q] = await Promise.all([
          apiGet<MarketArtifactResponse>("/api/v1/market/daily-report"),
          apiGet<MarketArtifactResponse>("/api/v1/market/mapping"),
          apiGet<MarketArtifactResponse>("/api/v1/market/review-queue")
        ])
        setReport(r.artifact)
        setMapping(m.artifact)
        setReview(q.artifact)
      } catch (e) {
        setError(e instanceof Error ? e.message : "failed to load market artifacts")
      }
    }
    void run()
  }, [])

  const reportSummary = (report?.summary as Record<string, unknown>) || {}
  const mappingItems = (mapping?.items as unknown[]) || []
  const reviewItems = (review?.items as unknown[]) || []

  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>Market Intelligence</h1>
          <p>Latest daily market artifacts from M1 loop</p>
        </div>
      </section>

      <div className="container">
        <section className="card section">
          {error ? <p style={{ color: "#b93a3a" }}>Error: {error}</p> : null}
          <div className="kpi">
            <div className="box">
              <h3>Listings</h3>
              <p>{String(reportSummary.listings_total ?? "-")}</p>
            </div>
            <div className="box">
              <h3>Mapped</h3>
              <p>{String(reportSummary.mapped_total ?? "-")}</p>
            </div>
            <div className="box">
              <h3>Needs Review</h3>
              <p>{String(reportSummary.review_queue_total ?? "-")}</p>
            </div>
            <div className="box">
              <h3>Candidates</h3>
              <p>{String(reportSummary.candidate_total ?? "-")}</p>
            </div>
          </div>

          <h3 style={{ marginTop: 16 }}>Recent Mapping Samples</h3>
          <pre style={{ overflowX: "auto", background: "#f7f9ff", padding: 12, borderRadius: 8 }}>
            {JSON.stringify(mappingItems.slice(0, 5), null, 2)}
          </pre>

          <h3 style={{ marginTop: 16 }}>Recent Review Queue Samples</h3>
          <pre style={{ overflowX: "auto", background: "#f7f9ff", padding: 12, borderRadius: 8 }}>
            {JSON.stringify(reviewItems.slice(0, 5), null, 2)}
          </pre>
        </section>
      </div>
    </main>
  )
}

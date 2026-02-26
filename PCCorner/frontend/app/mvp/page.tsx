"use client"

import { useEffect, useState } from "react"

import {
  apiGet,
  apiPost,
  BuildPricesResponse,
  BuildState,
  MarketArtifactResponse,
  PartPriceHistoryResponse,
  PartSummary
} from "@/lib/api"

type HealthResponse = {
  status: string
  env: string
}

type PartListResponse = {
  items: PartSummary[]
  page: number
  page_size: number
  total: number
}

type StepResult = {
  name: string
  ok: boolean
  detail: string
  required: boolean
}

export default function MvpProofPage() {
  const [steps, setSteps] = useState<StepResult[]>([])
  const [running, setRunning] = useState(true)

  useEffect(() => {
    const run = async () => {
      const out: StepResult[] = []

      const push = (name: string, ok: boolean, detail: string, required = true) => {
        out.push({ name, ok, detail, required })
        setSteps([...out])
      }

      let selectedPart: PartSummary | null = null
      let buildId = ""

      try {
        const health = await apiGet<HealthResponse>("/health")
        push("Health check", health.status === "ok", `status=${health.status}, env=${health.env}`)
      } catch (e) {
        push("Health check", false, e instanceof Error ? e.message : "request failed")
      }

      try {
        const parts = await apiGet<PartListResponse>("/api/v1/parts?category=CPU&page=1&page_size=10")
        selectedPart = parts.items[0] ?? null
        push(
          "Load product library",
          parts.items.length > 0,
          `category=CPU, items=${parts.items.length}, total=${parts.total}`
        )
      } catch (e) {
        push("Load product library", false, e instanceof Error ? e.message : "request failed")
      }

      try {
        const created = await apiPost<BuildState>("/api/v1/builds", { name: "MVP Proof Build" })
        buildId = created.build_id
        push("Create build", Boolean(buildId), `build_id=${buildId}`)
      } catch (e) {
        push("Create build", false, e instanceof Error ? e.message : "request failed")
      }

      if (buildId && selectedPart) {
        try {
          await apiPost<BuildState>(`/api/v1/builds/${buildId}/items`, {
            category: "CPU",
            product_id: selectedPart.opendb_id
          })
          push("Add product to build", true, `CPU=${selectedPart.opendb_id}`)
        } catch (e) {
          push("Add product to build", false, e instanceof Error ? e.message : "request failed")
        }
      } else {
        push("Add product to build", false, "missing build or part")
      }

      if (buildId) {
        try {
          const prices = await apiGet<BuildPricesResponse>(`/api/v1/builds/${buildId}/prices`)
          push(
            "Compute build prices",
            Array.isArray(prices.line_items),
            `line_items=${prices.line_items.length}, total=¥${prices.total.toFixed(2)}`
          )
        } catch (e) {
          push("Compute build prices", false, e instanceof Error ? e.message : "request failed")
        }
      }

      if (selectedPart) {
        try {
          const history = await apiGet<PartPriceHistoryResponse>(
            `/api/v1/parts/${selectedPart.opendb_id}/price-history?days=30`
          )
          push(
            "Read price history",
            Array.isArray(history.points),
            `product=${selectedPart.opendb_id}, points=${history.points.length}`
          )
        } catch (e) {
          push("Read price history", false, e instanceof Error ? e.message : "request failed")
        }
      }

      try {
        const market = await apiGet<MarketArtifactResponse>("/api/v1/market/daily-report")
        const summary = (market.artifact?.summary as Record<string, unknown>) || {}
        push(
          "Read market daily report",
          true,
          `day=${market.day}, listings=${String(summary.listings_total ?? "-")}, mapped=${String(summary.mapped_total ?? "-")}`
        )
      } catch (e) {
        push(
          "Read market daily report",
          false,
          e instanceof Error ? e.message : "request failed",
          false,
        )
      }

      setRunning(false)
    }

    void run()
  }, [])

  const okCount = steps.filter((s) => s.ok).length
  const requiredSteps = steps.filter((s) => s.required)
  const requiredOk = requiredSteps.filter((s) => s.ok).length
  const done = !running

  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>MVP Proof of Closure</h1>
          <p>Live checks across product facts, build flow, pricing, history, and market report.</p>
        </div>
      </section>

      <div className="container">
        <section className="card section">
          <p>
            Progress: {okCount}/{steps.length} passed | Required: {requiredOk}/{requiredSteps.length} {running ? "(running...)" : "(completed)"}
          </p>
          {done && requiredOk === requiredSteps.length ? (
            <p style={{ color: "#147a3f" }}><strong>Result: MVP closed-loop proof passed.</strong></p>
          ) : null}
          {done && requiredOk !== requiredSteps.length ? (
            <p style={{ color: "#b93a3a" }}><strong>Result: MVP proof has failed steps; inspect details below.</strong></p>
          ) : null}

          <table style={{ width: "100%", borderCollapse: "collapse", marginTop: 12 }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Step</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Status</th>
                <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Detail</th>
              </tr>
            </thead>
            <tbody>
              {steps.map((s) => (
                <tr key={s.name}>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{s.name}</td>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>
                    <span style={{ color: s.ok ? "#147a3f" : "#b93a3a" }}>{s.ok ? "PASS" : "FAIL"}</span>
                    {!s.required ? <span style={{ marginLeft: 8, color: "#6b7280" }}>(optional)</span> : null}
                  </td>
                  <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{s.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>
    </main>
  )
}

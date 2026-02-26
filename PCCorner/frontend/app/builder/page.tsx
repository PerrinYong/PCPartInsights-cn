"use client"

import Link from "next/link"
import { useEffect, useState } from "react"

import { apiGet, apiPost, BuildState, CompatibilityResponse } from "@/lib/api"
import { BUILD_CATEGORIES } from "@/lib/build-categories"

const STORAGE_KEY = "pcfacts_build_id"

export default function BuilderPage() {
  const [buildId, setBuildId] = useState<string>("")
  const [buildState, setBuildState] = useState<BuildState | null>(null)
  const [wattage, setWattage] = useState<number>(0)
  const [error, setError] = useState<string>("")

  useEffect(() => {
    const boot = async () => {
      try {
        const cached = window.localStorage.getItem(STORAGE_KEY)
        if (cached) {
          const existing = await apiGet<BuildState>(`/api/v1/builds/${cached}`)
          setBuildId(existing.build_id)
          setBuildState(existing)
          await loadCompatibility(existing.build_id)
          return
        }

        const created = await apiPost<BuildState>("/api/v1/builds", { name: "Default Build" })
        window.localStorage.setItem(STORAGE_KEY, created.build_id)
        setBuildId(created.build_id)
        setBuildState(created)
        await loadCompatibility(created.build_id)
      } catch (e) {
        setError(e instanceof Error ? e.message : "failed to initialize builder")
      }
    }

    const loadCompatibility = async (id: string) => {
      const resp = await apiGet<CompatibilityResponse>(`/api/v1/builds/${id}/compatibility`)
      setWattage(resp.estimated_wattage)
    }

    void boot()
  }, [])

  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>Choose Your Parts</h1>
          <p>Build ID: {buildId || "initializing..."}</p>
          {buildId ? (
            <div style={{ display: "flex", gap: 10, marginTop: 10 }}>
              <Link className="btn" href={`/build/${buildId}`}>
                Open Build Detail
              </Link>
              <Link className="btn secondary" href={`/build/${buildId}/prices`}>
                Open Prices
              </Link>
            </div>
          ) : null}
        </div>
      </section>

      <div className="container">
        <section className="card section">
          <div style={{ display: "flex", gap: 10, marginBottom: 10, flexWrap: "wrap" }}>
            <span className="status-ok">Compatibility: no known issues</span>
            <span className="status-watt">Estimated Wattage: {wattage}W</span>
          </div>

          {error ? <p style={{ color: "#b93a3a" }}>Backend unavailable: {error}</p> : null}

          <div className="builder-grid">
            {BUILD_CATEGORIES.map((row) => (
              <div className="row" key={row.slug}>
                <strong>{row.label}</strong>
                <div>
                  <Link className="btn" href={`/pick/${row.slug}?build_id=${encodeURIComponent(buildId)}`}>
                    Choose {row.label}
                  </Link>
                </div>
                <div>{buildState?.items[row.apiCategory] ?? "--"}</div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </main>
  )
}

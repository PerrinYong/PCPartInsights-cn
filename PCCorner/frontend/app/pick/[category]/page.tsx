"use client"

import Link from "next/link"
import { useParams, useRouter, useSearchParams } from "next/navigation"
import { useEffect, useMemo, useState } from "react"

import { apiGet, apiPost, PartSummary } from "@/lib/api"
import { findCategoryBySlug } from "@/lib/build-categories"

type PartListResponse = {
  items: PartSummary[]
  page: number
  page_size: number
  total: number
}

type RouteParams = {
  category: string
}

export default function PickCategoryPage() {
  const params = useParams<RouteParams>()
  const router = useRouter()
  const searchParams = useSearchParams()
  const buildId = searchParams.get("build_id") ?? ""
  const categorySlug = params.category

  const category = useMemo(() => findCategoryBySlug(categorySlug), [categorySlug])

  const [items, setItems] = useState<PartSummary[]>([])
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(true)
  const [addingProductId, setAddingProductId] = useState("")
  const [query, setQuery] = useState("")

  useEffect(() => {
    const run = async () => {
      if (!category) {
        setError(`Unknown category: ${categorySlug}`)
        setLoading(false)
        return
      }

      try {
        const data = await apiGet<PartListResponse>(
          `/api/v1/parts?category=${encodeURIComponent(category.apiCategory)}&q=${encodeURIComponent(query)}&page=1&page_size=50`
        )
        setItems(data.items)
      } catch (e) {
        setError(e instanceof Error ? e.message : "failed to load")
      } finally {
        setLoading(false)
      }
    }

    void run()
  }, [category, categorySlug, query])

  const onAdd = async (productId: string) => {
    if (!buildId || !category) {
      setError("Missing build_id. Please open this page from Builder.")
      return
    }
    try {
      setAddingProductId(productId)
      await apiPost(`/api/v1/builds/${buildId}/items`, {
        category: category.apiCategory,
        product_id: productId
      })
      router.push("/builder")
    } catch (e) {
      setError(e instanceof Error ? e.message : "failed to add item")
    } finally {
      setAddingProductId("")
    }
  }

  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>Choose a {category?.label ?? categorySlug}</h1>
          <p>Compatible products for current build</p>
        </div>
      </section>

      <div className="container">
        <section className="card section">
          <div style={{ marginBottom: 12, color: "#5d6584", display: "flex", gap: 12 }}>
            <Link href="/builder">Back to Builder</Link>
            {buildId ? <span>Build ID: {buildId}</span> : <span style={{ color: "#b93a3a" }}>No build selected</span>}
          </div>

          {error ? <p style={{ color: "#b93a3a" }}>Error: {error}</p> : null}
          <div style={{ marginBottom: 10 }}>
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search model / brand"
              style={{ width: "100%", maxWidth: 360, padding: "8px 10px", border: "1px solid #d8deee", borderRadius: 8 }}
            />
          </div>
          {loading ? <p>Loading...</p> : null}

          {!loading ? (
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr>
                  <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Name</th>
                  <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Manufacturer</th>
                  <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Source</th>
                  <th style={{ textAlign: "left", borderBottom: "1px solid #d8deee", padding: "8px 0" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.opendb_id}>
                    <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{item.name}</td>
                    <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{item.manufacturer ?? "-"}</td>
                    <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>{item.source_layer}</td>
                    <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>
                      <button
                        className="btn"
                        disabled={!buildId || addingProductId === item.opendb_id}
                        onClick={() => void onAdd(item.opendb_id)}
                      >
                        {addingProductId === item.opendb_id ? "Adding..." : "Add"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : null}

          {!loading && !error && items.length === 0 ? <p>No parts found for this category.</p> : null}
        </section>
      </div>
    </main>
  )
}

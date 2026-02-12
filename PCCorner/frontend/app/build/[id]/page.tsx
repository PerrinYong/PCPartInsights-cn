import Link from "next/link"

type Params = {
  params: {
    id: string
  }
}

export default function BuildDetailPage({ params }: Params) {
  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>Build #{params.id}</h1>
        </div>
      </section>

      <div className="container">
        <section className="card section">
          <p>This page will show saved build details and compatibility summary.</p>
          <div style={{ display: "flex", gap: 10 }}>
            <Link className="btn" href={`/build/${params.id}/prices`}>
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

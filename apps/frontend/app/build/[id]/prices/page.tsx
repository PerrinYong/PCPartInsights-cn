import Link from "next/link"

type Params = {
  params: {
    id: string
  }
}

export default function BuildPricesPage({ params }: Params) {
  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>Prices by Merchant</h1>
        </div>
      </section>

      <div className="container">
        <section className="card section">
          <p>Build ID: {params.id}</p>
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
              <tr>
                <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>CPU</td>
                <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>-</td>
                <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>-</td>
                <td style={{ padding: "10px 0", borderBottom: "1px solid #eef1f8" }}>-</td>
              </tr>
            </tbody>
          </table>

          <div style={{ marginTop: 14 }}>
            <Link className="btn secondary" href={`/build/${params.id}`}>
              Back to Build
            </Link>
          </div>
        </section>
      </div>
    </main>
  )
}

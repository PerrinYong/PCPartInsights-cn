import Link from "next/link"

export default function HomePage() {
  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>StoneHeart&apos;s PCCorner</h1>
          <p>Product facts + compatibility + merchant prices + JD Union compliant links.</p>
        </div>
      </section>

      <div className="container">
        <section className="card section">
          <h2>MVP Modules</h2>
          <div className="kpi">
            <div className="box">
              <h3>Builder</h3>
              <p>Row-based part list and compatibility status.</p>
              <Link className="btn" href="/builder">
                Open Builder
              </Link>
            </div>
            <div className="box">
              <h3>Part Picker</h3>
              <p>Category list with filters and quick add loop.</p>
              <Link className="btn" href="/pick/cpu">
                Pick CPU
              </Link>
            </div>
            <div className="box">
              <h3>Price View</h3>
              <p>Merchant quotes and buy links based on latest market snapshots.</p>
              <Link className="btn" href="/builder">
                Open Live Build Prices
              </Link>
            </div>
            <div className="box">
              <h3>Market Dashboard</h3>
              <p>Daily report, mapping summary, and review queue snapshots.</p>
              <Link className="btn" href="/market">
                Open Market
              </Link>
            </div>
            <div className="box">
              <h3>MVP Proof</h3>
              <p>Live closure verification across core data and build APIs.</p>
              <Link className="btn" href="/mvp">
                Run MVP Proof
              </Link>
            </div>
          </div>
        </section>
      </div>
    </main>
  )
}

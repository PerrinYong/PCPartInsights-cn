import Link from "next/link"

export default function HomePage() {
  return (
    <main>
      <section className="hero">
        <div className="container">
          <h1>Build Better PCs with Market Facts</h1>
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
              <p>Overview and prices-by-merchant navigation.</p>
              <Link className="btn" href="/build/demo/prices">
                View Prices
              </Link>
            </div>
          </div>
        </section>
      </div>
    </main>
  )
}

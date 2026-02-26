import Link from "next/link"

export function TopNav() {
  return (
    <header className="topnav">
      <div className="container topnav-inner">
        <div className="brand">StoneHeart&apos;s PCCorner</div>
        <nav className="nav-links">
          <Link href="/">Home</Link>
          <Link href="/builder">Builder</Link>
          <Link href="/pick/cpu">Products</Link>
          <Link href="/market">Market</Link>
          <Link href="/mvp">MVP Proof</Link>
          <Link href="/policy/privacy">Privacy</Link>
        </nav>
      </div>
    </header>
  )
}

import Link from "next/link"

export function TopNav() {
  return (
    <header className="topnav">
      <div className="container topnav-inner">
        <div className="brand">StoneHeart&apos;s PCCorner</div>
        <nav className="nav-links">
          <Link href="/builder">Builder</Link>
          <Link href="/pick/cpu">Products</Link>
          <Link href="/build/demo">Saved Builds</Link>
          <Link href="/build/demo/prices">Prices</Link>
          <Link href="/policy/privacy">Privacy</Link>
        </nav>
      </div>
    </header>
  )
}

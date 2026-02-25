import type { Metadata } from "next"
import { TopNav } from "@/components/top-nav"
import { SITE_CONFIG } from "@/lib/site-config"
import "./globals.css"

export const metadata: Metadata = {
  title: SITE_CONFIG.name,
  description: "PCCorner: China-first PC parts builder and market intelligence"
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>
        <TopNav />
        {children}
        <footer className="site-footer">
          <div className="container site-footer-inner">
            <a href={SITE_CONFIG.icpUrl} target="_blank" rel="noopener noreferrer">
              {SITE_CONFIG.icpNumber}
            </a>
          </div>
        </footer>
      </body>
    </html>
  )
}

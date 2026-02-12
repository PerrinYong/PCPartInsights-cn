import type { Metadata } from "next"
import { TopNav } from "@/components/top-nav"
import "./globals.css"

export const metadata: Metadata = {
  title: "StoneHeart's PCCorner",
  description: "PCCorner: China-first PC parts builder and market intelligence"
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>
        <TopNav />
        {children}
      </body>
    </html>
  )
}

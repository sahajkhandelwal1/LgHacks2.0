import type React from "react"
import type { Metadata } from "next"
import { Inter, Space_Grotesk, Bungee } from "next/font/google"
import "./globals.css"

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" })
const spaceGrotesk = Space_Grotesk({ subsets: ["latin"], variable: "--font-space" })
const bungee = Bungee({ weight: "400", subsets: ["latin"], variable: "--font-graffiti" })

export const metadata: Metadata = {
  title: "Pharos - AI-Powered Walking Route Safety",
  description: "Find the safest walking routes in cities using AI-predicted safety scores based on crime data.",
  generator: "v0.app",
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en">
      <body className={`${inter.variable} ${spaceGrotesk.variable} ${bungee.variable} font-sans antialiased`}>
        {children}
      </body>
    </html>
  )
}

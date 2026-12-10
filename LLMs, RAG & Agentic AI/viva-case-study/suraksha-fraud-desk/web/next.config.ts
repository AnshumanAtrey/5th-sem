import type { NextConfig } from "next"

// A static site: every number is computed at build time or in the browser from public/data/, and Claude is never
// called from the page, so `next build` writes plain files to out/ that any static server can serve.
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  devIndicators: false,
}

export default nextConfig

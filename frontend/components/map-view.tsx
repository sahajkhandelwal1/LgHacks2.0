"use client"

import { useEffect, useRef } from "react"
import type { MapViewProps } from "./map-view-props"

export default function MapView({ routes, selectedRoute }: MapViewProps) {
  const iframeRef = useRef<HTMLIFrameElement>(null)

  useEffect(() => {
    console.log("[v0] MapView: Routes or selectedRoute changed", {
      routesCount: routes.length,
      selectedRouteId: selectedRoute?.id,
    })

    // Send route data to iframe
    if (iframeRef.current?.contentWindow) {
      iframeRef.current.contentWindow.postMessage(
        {
          type: "UPDATE_ROUTES",
          data: {
            routes: routes,
            selectedRouteId: selectedRoute?.id,
          },
        },
        "*",
      )
    }
  }, [routes, selectedRoute])

  return (
    <div className="w-full h-full relative">
      <iframe ref={iframeRef} src="/map.html" className="w-full h-full border-0" title="Pharos Map" />
    </div>
  )
}

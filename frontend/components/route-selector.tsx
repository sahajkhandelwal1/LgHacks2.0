"use client"

import type { Route } from "@/app/page"

type RouteSelectorProps = {
  routes: Route[]
  selectedRoute: Route | null
  onSelectRoute: (route: Route) => void
}

const ShieldIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"
    />
  </svg>
)

const ZapIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
  </svg>
)

const ScaleIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M3 6l3 1m0 0l-3 9a5.002 5.002 0 006.001 0M6 7l3 9M6 7l6-2m6 2l3-1m-3 1l-3 9a5.002 5.002 0 006.001 0M18 7l3 9m-3-9l-6-2m0-2v2m0 16V5m0 16H9m3 0h3"
    />
  </svg>
)

const StarIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"
    />
  </svg>
)

export default function RouteSelector({ routes, selectedRoute, onSelectRoute }: RouteSelectorProps) {
  console.log(
    "[v0] RouteSelector rendering with routes:",
    routes.map((r) => ({
      id: r.id,
      type: r.type,
      duration: r.duration,
      distance: r.distance,
    })),
  )

  const getRouteIcon = (type: Route["type"]) => {
    switch (type) {
      case "safest":
        return <ShieldIcon />
      case "balanced":
        return <ScaleIcon />
      case "fastest":
        return <ZapIcon />
      case "best":
        return <StarIcon />
    }
  }

  const getRouteLabel = (type: Route["type"]) => {
    switch (type) {
      case "safest":
        return "Safest Route"
      case "balanced":
        return "Balanced Route"
      case "fastest":
        return "Fastest Route"
      case "best":
        return "Best Route"
    }
  }

  const getRouteBgColor = (type: Route["type"], isSelected: boolean) => {
    if (isSelected) {
      switch (type) {
        case "safest":
          return "from-green-500/10 to-transparent border-green-500"
        case "balanced":
          return "from-blue-500/10 to-transparent border-blue-500"
        case "fastest":
          return "from-red-500/10 to-transparent border-red-500"
        case "best":
          return "from-green-500/10 to-transparent border-green-500"
      }
    }
    return "from-white/5 to-transparent border-white/10"
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {routes.map((route) => (
        <button
          key={route.id}
          onClick={() => onSelectRoute(route)}
          className={`group relative p-6 rounded-2xl border transition-all duration-300 text-left overflow-hidden ${
            selectedRoute?.id === route.id
              ? `bg-gradient-to-br ${getRouteBgColor(route.type, true)} shadow-xl scale-[1.02]`
              : `bg-gradient-to-br ${getRouteBgColor(route.type, false)} hover:border-white/30 hover:bg-white/10 backdrop-blur-sm`
          }`}
          style={selectedRoute?.id === route.id ? { boxShadow: `0 20px 40px -12px ${route.color}40` } : undefined}
        >
          <div className="absolute inset-0 bg-gradient-to-br from-white/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300" />

          <div className="relative z-10">
            <div className="flex items-center gap-3 mb-4">
              <div
                className={`p-2 rounded-xl transition-colors duration-300`}
                style={{
                  backgroundColor: selectedRoute?.id === route.id ? route.color : `${route.color}20`,
                  color: selectedRoute?.id === route.id ? "#0B132B" : route.color,
                }}
              >
                {getRouteIcon(route.type)}
              </div>
              <span className="font-semibold text-[#E2E8F0] text-lg font-[family-name:var(--font-graffiti)]">
                {getRouteLabel(route.type)}
              </span>
            </div>

            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-sm text-[#E2E8F0]/60">Distance</span>
                <span className="font-medium text-[#E2E8F0]">{route.distance}</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-[#E2E8F0]/60">Duration</span>
                <span className="font-medium text-[#E2E8F0]">{route.duration}</span>
              </div>
              <div className="flex justify-between items-center pt-2 border-t border-white/10">
                <span className="text-sm text-[#E2E8F0]/60">Safety Score</span>
                <span className="font-bold text-2xl" style={{ color: route.color }}>
                  {route.safetyScore}
                </span>
              </div>
            </div>
          </div>
        </button>
      ))}
    </div>
  )
}

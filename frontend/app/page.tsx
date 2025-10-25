"use client"

import { useState, useEffect } from "react"
import MapView from "@/components/map-view"
import Header from "@/components/header"
import RouteSelector from "@/components/route-selector"
import RouteInfoCard from "@/components/route-info-card"
import AlertBanner from "@/components/alert-banner"
import PlacesAutocomplete from "@/components/places-autocomplete"
import { NavigationView } from "@/components/navigation-view"

export type Route = {
  id: number
  type: "safest" | "balanced" | "fastest" | "best"
  color: string
  distance: string
  duration: string
  safetyScore: number
  geometry: any
  steps?: any[]
  explanation?: string
}

const mockRoutes: Route[] = [
  {
    id: 1,
    type: "safest",
    color: "#22C55E",
    distance: "2.1 mi",
    duration: "24 min",
    safetyScore: 92,
    geometry: [
      { lat: 37.77, lng: -122.42 },
      { lat: 37.775, lng: -122.415 },
      { lat: 37.78, lng: -122.41 },
    ],
    explanation:
      "This route avoids areas with higher nighttime incidents near Market Street. It takes you through well-lit residential areas with consistent foot traffic.",
  },
  {
    id: 2,
    type: "balanced",
    color: "#FACC15",
    distance: "1.9 mi",
    duration: "21 min",
    safetyScore: 76,
    geometry: [
      { lat: 37.77, lng: -122.42 },
      { lat: 37.78, lng: -122.415 },
      { lat: 37.79, lng: -122.4 },
    ],
    explanation:
      "This route balances safety and speed, passing through moderately busy streets with good visibility and regular police patrols.",
  },
  {
    id: 3,
    type: "fastest",
    color: "#EF4444",
    distance: "1.6 mi",
    duration: "18 min",
    safetyScore: 55,
    geometry: [
      { lat: 37.77, lng: -122.42 },
      { lat: 37.785, lng: -122.405 },
      { lat: 37.8, lng: -122.39 },
    ],
    explanation:
      "This is the quickest route but passes through areas with limited lighting and lower foot traffic during evening hours.",
  },
  {
    id: 4,
    type: "best",
    color: "#22C55E",
    distance: "1.7 mi",
    duration: "20 min",
    safetyScore: 85,
    geometry: [
      { lat: 37.77, lng: -122.42 },
      { lat: 37.78, lng: -122.415 },
      { lat: 37.79, lng: -122.4 },
    ],
    explanation: "This route is the best option, balancing distance, duration, and safety effectively.",
  },
]

export default function PharosApp() {
  const [origin, setOrigin] = useState("")
  const [destination, setDestination] = useState("")
  const [routes, setRoutes] = useState<Route[]>([])
  const [selectedRoute, setSelectedRoute] = useState<Route | null>(null)
  const [showAlert, setShowAlert] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [isMinimized, setIsMinimized] = useState(false)
  const [isNavigating, setIsNavigating] = useState(false)

  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      if (event.data.type === "ROUTE_SELECTED") {
        const routeId = event.data.data.routeId
        const route = routes.find((r) => r.id === routeId)
        if (route) {
          setSelectedRoute(route)
        }
      }
    }

    window.addEventListener("message", handleMessage)
    return () => window.removeEventListener("message", handleMessage)
  }, [routes])

  const handleFindRoutes = async () => {
    if (!origin || !destination) {
      setError("Please enter both origin and destination")
      return
    }

    setLoading(true)
    setError(null)

    try {
      const routesResponse = await fetch("/api/routes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ origin, destination }),
      })

      if (!routesResponse.ok) {
        throw new Error("Failed to fetch routes")
      }

      const routesData = await routesResponse.json()

      console.log(
        "[v0] Routes from API:",
        routesData.routes.map((r: any) => ({
          distance: r.distance,
          duration: r.duration,
        })),
      )

      const safetyResponse = await fetch("/api/analyze-safety", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          routes: routesData.routes,
          origin: routesData.origin,
          destination: routesData.destination,
        }),
      })

      if (!safetyResponse.ok) {
        throw new Error("Failed to analyze route safety")
      }

      const safetyData = await safetyResponse.json()

      console.log(
        "[v0] Routes from safety API:",
        safetyData.routes.map((r: any) => ({
          distance: r.distance,
          duration: r.duration,
          type: r.type,
        })),
      )

      const typeColors = {
        safest: "#22C55E",
        balanced: "#3B82F6",
        fastest: "#EF4444",
        best: "#22C55E", // Best route uses green like safest
      }

      const formattedRoutes: Route[] = safetyData.routes.map((route: any, index: number) => {
        console.log(`[v0] Formatting route ${index + 1}:`, {
          rawDistance: route.distance,
          rawDuration: route.duration,
          type: route.type,
        })

        return {
          id: index + 1,
          type: route.type,
          color: typeColors[route.type as keyof typeof typeColors],
          distance: `${(route.distance / 1609.34).toFixed(1)} mi`,
          duration: `${Math.round(route.duration / 60)} min`,
          safetyScore: route.safetyScore,
          geometry: route.geometry,
          steps: route.steps,
          explanation: route.explanation,
        }
      })

      console.log(
        "[v0] Final formatted routes:",
        formattedRoutes.map((r) => ({
          type: r.type,
          distance: r.distance,
          duration: r.duration,
        })),
      )

      setRoutes(formattedRoutes)
      setSelectedRoute(formattedRoutes[0])
      setShowAlert(true)
    } catch (err) {
      console.error("[v0] Error fetching routes:", err)
      setError("Failed to find routes. Please try again.")
    } finally {
      setLoading(false)
    }
  }

  const handleStartNavigation = () => {
    if (!selectedRoute) return
    setIsNavigating(true)
  }

  const handleMinimizeToggle = () => {
    console.log("[v0] Minimize button clicked, current state:", isMinimized)
    setIsMinimized(!isMinimized)
  }

  if (isNavigating && selectedRoute && selectedRoute.steps) {
    return (
      <NavigationView
        route={{
          id: selectedRoute.id,
          type: selectedRoute.type,
          color: selectedRoute.color,
          geometry: selectedRoute.geometry,
          steps: selectedRoute.steps,
          distance: Number.parseFloat(selectedRoute.distance) * 1609.34, // Convert miles back to meters
          duration: Number.parseInt(selectedRoute.duration) * 60, // Convert minutes back to seconds
          safetyScore: selectedRoute.safetyScore,
          explanation: selectedRoute.explanation,
        }}
        onExit={() => setIsNavigating(false)}
      />
    )
  }

  return (
    <div className="min-h-screen text-foreground relative overflow-hidden">
      <Header />

      {showAlert && <AlertBanner onClose={() => setShowAlert(false)} />}

      <main className="relative h-[calc(100vh-80px)]">
        <div className="absolute inset-0 z-0">
          <MapView routes={routes} selectedRoute={selectedRoute} />
        </div>

        <div className="absolute top-8 left-1/2 -translate-x-1/2 z-10 w-full max-w-4xl px-6">
          <div className="glass-effect-strong rounded-2xl p-8 box-glow">
            {routes.length === 0 && (
              <div className="text-center mb-8 space-y-4">
                <div className="flex items-center justify-center gap-3 mb-4">
                  <div className="relative w-12 h-12">
                    <div className="absolute top-0.5 left-1/2 -translate-x-1/2 w-1.5 h-1.5 bg-primary rounded-full shadow-lg shadow-primary/50 z-20" />
                    <svg
                      viewBox="0 0 24 24"
                      fill="none"
                      className="w-12 h-12 text-primary"
                      xmlns="http://www.w3.org/2000/svg"
                    >
                      <path
                        d="M12 2L10 6M12 2L14 6M12 2V6"
                        stroke="currentColor"
                        strokeWidth="1.5"
                        strokeLinecap="round"
                        className="opacity-40"
                      />
                      <path
                        d="M10 6L9 18H15L14 6"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        fill="currentColor"
                        fillOpacity="0.3"
                      />
                      <path
                        d="M7 18H17L18 22H6L7 18Z"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        fill="currentColor"
                        fillOpacity="0.5"
                      />
                      <line
                        x1="9.5"
                        y1="10"
                        x2="14.5"
                        y2="10"
                        stroke="currentColor"
                        strokeWidth="1"
                        className="opacity-60"
                      />
                      <line
                        x1="9.2"
                        y1="14"
                        x2="14.8"
                        y2="14"
                        stroke="currentColor"
                        strokeWidth="1"
                        className="opacity-60"
                      />
                    </svg>
                  </div>
                </div>
                <h1 className="font-[family-name:var(--font-graffiti)] text-5xl md:text-6xl font-bold text-balance text-glow leading-tight">
                  Navigate with confidence
                </h1>
                <p className="text-lg md:text-xl text-muted-foreground max-w-2xl mx-auto text-pretty leading-relaxed">
                  AI-powered route planning that prioritizes your safety. Get real-time safety scores and intelligent
                  recommendations.
                </p>
              </div>
            )}

            <div className="flex flex-col md:flex-row gap-4">
              <PlacesAutocomplete
                value={origin}
                onChange={setOrigin}
                placeholder="Starting point"
                onPlaceSelected={(place) => console.log("[v0] Origin selected:", place)}
              />
              <PlacesAutocomplete
                value={destination}
                onChange={setDestination}
                placeholder="Destination"
                onPlaceSelected={(place) => console.log("[v0] Destination selected:", place)}
              />
              <button
                onClick={handleFindRoutes}
                disabled={loading}
                className="px-8 py-4 bg-primary text-primary-foreground font-semibold rounded-xl hover:bg-primary/90 transition-all shadow-lg hover:shadow-primary/30 hover:scale-[1.02] active:scale-[0.98] whitespace-nowrap text-lg font-[family-name:var(--font-graffiti)] disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? "Finding Routes..." : "Find Routes"}
              </button>
            </div>

            {error && (
              <div className="mt-4 p-4 bg-red-500/10 border border-red-500/20 rounded-xl text-red-400 text-sm">
                {error}
              </div>
            )}
          </div>
        </div>

        {routes.length > 0 && (
          <div className="absolute bottom-8 left-1/2 -translate-x-1/2 z-10 w-full max-w-7xl px-6">
            <div className="glass-effect-strong rounded-2xl box-glow overflow-hidden transition-all duration-500 ease-in-out">
              <div className="flex items-center justify-between p-4 border-b border-border/50">
                <div className="flex items-center gap-3">
                  <div className="w-2 h-2 bg-primary rounded-full animate-pulse" />
                  <h3 className="font-[family-name:var(--font-graffiti)] text-lg font-semibold text-primary">
                    {isMinimized ? "Routes Available" : "Your Routes"}
                  </h3>
                  {isMinimized && selectedRoute && (
                    <span className="text-sm text-muted-foreground">
                      {routes.length} route{routes.length > 1 ? "s" : ""} found
                    </span>
                  )}
                </div>
                <button
                  onClick={handleMinimizeToggle}
                  className="p-2 hover:bg-white/10 rounded-lg transition-all hover:scale-110 active:scale-95 pointer-events-auto relative z-50"
                  aria-label={isMinimized ? "Expand routes" : "Minimize routes"}
                  type="button"
                >
                  <svg
                    className={`w-5 h-5 text-primary transition-transform duration-300 ${isMinimized ? "rotate-180" : ""}`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </button>
              </div>

              <div
                className={`transition-all duration-500 ease-in-out ${
                  isMinimized ? "max-h-0 opacity-0" : "max-h-[600px] opacity-100"
                }`}
              >
                <div className="p-6">
                  <RouteSelector routes={routes} selectedRoute={selectedRoute} onSelectRoute={setSelectedRoute} />

                  {selectedRoute && (
                    <div className="mt-6 pt-6 border-t border-border/50 space-y-4">
                      <RouteInfoCard route={selectedRoute} />

                      <button
                        onClick={handleStartNavigation}
                        className="w-full px-6 py-4 bg-primary text-primary-foreground font-semibold rounded-xl hover:bg-primary/90 transition-all shadow-lg hover:shadow-primary/30 hover:scale-[1.02] active:scale-[0.98] text-lg font-[family-name:var(--font-graffiti)] flex items-center justify-center gap-3"
                      >
                        <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
                          />
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                          />
                        </svg>
                        Start
                      </button>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

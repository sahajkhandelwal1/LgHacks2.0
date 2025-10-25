"use client"

import { useEffect, useState, useRef } from "react"

interface NavigationStep {
  instruction: string
  distance: number
  duration: number
  maneuver: {
    type: string
    modifier?: string
    location: [number, number]
  }
}

interface NavigationViewProps {
  route: {
    id: number
    type: string
    geometry: any
    color: string
    steps: NavigationStep[]
    distance: number
    duration: number
    safetyScore: number
    explanation?: string
  }
  onExit: () => void
}

export function NavigationView({ route, onExit }: NavigationViewProps) {
  const [currentStepIndex, setCurrentStepIndex] = useState(0)
  const mapIframeRef = useRef<HTMLIFrameElement>(null)

  useEffect(() => {
    const timer = setTimeout(() => {
      if (mapIframeRef.current?.contentWindow) {
        console.log("[v0] Sending START_NAVIGATION message with route:", route);
        console.log("[v0] Route geometry:", route.geometry);
        console.log("[v0] Route color:", route.color);
        console.log("[v0] Route type:", route.type);
        console.log("[v0] Route id:", route.id);
        
        // Ensure we have the required data
        if (!route.geometry) {
          console.error("[v0] Missing route geometry!");
          return;
        }
        if (!route.color) {
          console.error("[v0] Missing route color!");
          return;
        }
        
        mapIframeRef.current.contentWindow.postMessage(
          {
            type: "START_NAVIGATION",
            data: {
              route: {
                id: route.id,
                geometry: route.geometry,
                color: route.color,
              },
            },
          },
          "*",
        )
      }
    }, 2000) // Increased delay to ensure map is fully loaded

    return () => clearTimeout(timer)
  }, [route])

  const currentStep = route.steps[currentStepIndex]
  const nextStep = route.steps[currentStepIndex + 1]

  const formatDistance = (meters: number) => {
    if (meters < 1000) {
      return `${Math.round(meters)} m`
    }
    return `${(meters / 1000).toFixed(1)} km`
  }

  const formatTimeRemaining = (seconds: number) => {
    const minutes = Math.round(seconds / 60)
    if (minutes < 60) {
      return `${minutes} min`
    }
    const hours = Math.floor(minutes / 60)
    const remainingMinutes = minutes % 60
    return `${hours}h ${remainingMinutes}m`
  }

  const getETA = (seconds: number) => {
    const now = new Date()
    const eta = new Date(now.getTime() + seconds * 1000)
    return eta.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", hour12: true })
  }

  const getManeuverIcon = (type: string, modifier?: string) => {
    const iconClass = "w-8 h-8"

    if (type === "turn") {
      if (modifier?.includes("left")) {
        return (
          <svg className={iconClass} fill="currentColor" viewBox="0 0 24 24">
            <path d="M14 7l-5 5 5 5V7z" />
          </svg>
        )
      }
      if (modifier?.includes("right")) {
        return (
          <svg className={iconClass} fill="currentColor" viewBox="0 0 24 24">
            <path d="M10 17l5-5-5-5v10z" />
          </svg>
        )
      }
    }
    if (type === "arrive") {
      return (
        <svg className={iconClass} fill="currentColor" viewBox="0 0 24 24">
          <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z" />
        </svg>
      )
    }
    return (
      <svg className={iconClass} fill="currentColor" viewBox="0 0 24 24">
        <path d="M12 4l-1.41 1.41L16.17 11H4v2h12.17l-5.58 5.59L12 20l8-8z" />
      </svg>
    )
  }

  const remainingTimeSeconds = route.steps.slice(currentStepIndex).reduce((sum, step) => sum + step.duration, 0)

  return (
    <div className="fixed inset-0 z-50 bg-[#0B132B] flex flex-col">
      <div className="bg-[#1a2332] border-b border-[#2a3442] p-4 shadow-lg">
        <div className="flex items-center justify-between mb-2">
          <button
            onClick={onExit}
            className="w-10 h-10 rounded-full bg-[#0B132B] border border-[#2a3442] flex items-center justify-center hover:bg-[#1a2332] transition-colors"
          >
            <svg className="w-5 h-5 text-[#FFD60A]" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
          <div className="text-right">
            <p className="text-xs text-gray-400">
              Step {currentStepIndex + 1} of {route.steps.length}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <div className="text-[#FFD60A]">
            {getManeuverIcon(currentStep.maneuver.type, currentStep.maneuver.modifier)}
          </div>
          <div className="flex-1">
            <h2 className="text-lg font-semibold text-white">{currentStep.instruction}</h2>
            <p className="text-sm text-[#FFD60A] font-medium">
              {formatDistance(currentStep.distance)}
            </p>
          </div>
        </div>

        {nextStep && (
          <div className="mt-3 pt-3 border-t border-[#2a3442] flex items-center gap-3 text-sm text-gray-400">
            <div className="text-gray-500">{getManeuverIcon(nextStep.maneuver.type, nextStep.maneuver.modifier)}</div>
            <p>Then {nextStep.instruction?.toLowerCase()}</p>
          </div>
        )}
      </div>

      <div className="flex-1 relative">
        <iframe ref={mapIframeRef} src="/map.html" className="w-full h-full border-0" title="Navigation Map" />
      </div>

      <div className="bg-[#1a2332] border-t border-[#2a3442] p-4">
        <div className="flex items-center justify-between text-sm">
          <div>
            <p className="text-gray-400">Distance</p>
            <p className="text-white font-semibold">
              {formatDistance(route.steps.slice(currentStepIndex).reduce((sum, step) => sum + step.distance, 0))}
            </p>
          </div>
          <div>
            <p className="text-gray-400">Time Left</p>
            <p className="text-white font-semibold">{formatTimeRemaining(remainingTimeSeconds)}</p>
          </div>
          <div>
            <p className="text-gray-400">ETA</p>
            <p className="text-white font-semibold">{getETA(remainingTimeSeconds)}</p>
          </div>
        </div>
      </div>
    </div>
  )
}

"use client"

import { useState, useEffect, useRef } from "react"

interface PlacesAutocompleteProps {
  value: string
  onChange: (value: string) => void
  placeholder: string
  onPlaceSelected?: (place: { address: string; coordinates: [number, number] }) => void
}

interface MapboxSuggestion {
  place_name: string
  center: [number, number]
}

export default function PlacesAutocomplete({ value, onChange, placeholder, onPlaceSelected }: PlacesAutocompleteProps) {
  const [suggestions, setSuggestions] = useState<MapboxSuggestion[]>([])
  const [showSuggestions, setShowSuggestions] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const debounceRef = useRef<NodeJS.Timeout>()
  const wrapperRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    console.log("[v0] PlacesAutocomplete mounted for:", placeholder)
  }, [])

  useEffect(() => {
    // Close suggestions when clicking outside
    const handleClickOutside = (event: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target as Node)) {
        console.log("[v0] Clicked outside, closing suggestions")
        setShowSuggestions(false)
      }
    }

    document.addEventListener("mousedown", handleClickOutside)
    return () => document.removeEventListener("mousedown", handleClickOutside)
  }, [])

  useEffect(() => {
    console.log("[v0] Input value changed:", value, "Length:", value.length)

    // Clear previous debounce
    if (debounceRef.current) {
      clearTimeout(debounceRef.current)
    }

    // Don't search if input is too short
    if (value.length < 3) {
      console.log("[v0] Input too short, clearing suggestions")
      setSuggestions([])
      setShowSuggestions(false)
      return
    }

    console.log("[v0] Starting debounce timer for search...")

    // Debounce the search
    debounceRef.current = setTimeout(async () => {
      console.log("[v0] Debounce complete, fetching suggestions for:", value)
      setIsLoading(true)

      try {
        const url = `https://api.mapbox.com/geocoding/v5/mapbox.places/${encodeURIComponent(value)}.json?access_token=pk.eyJ1Ijoic2FoYWpraGFuZGVsd2FsIiwiYSI6ImNtaDZsMGdzMjBkYTYyam9hOXg0cmw4bjEifQ.hvnMCT1ZYKsXVqneR2hgJA&types=address,place&limit=5`
        console.log("[v0] Fetching from:", url)

        const response = await fetch(url)
        console.log("[v0] Response status:", response.status, response.statusText)

        const data = await response.json()
        console.log("[v0] Response data:", data)

        if (data.features) {
          console.log("[v0] Found", data.features.length, "suggestions")
          setSuggestions(data.features)
          setShowSuggestions(true)
        } else {
          console.log("[v0] No features in response")
        }
      } catch (error) {
        console.error("[v0] Error fetching suggestions:", error)
      } finally {
        setIsLoading(false)
      }
    }, 300)

    return () => {
      if (debounceRef.current) {
        clearTimeout(debounceRef.current)
      }
    }
  }, [value])

  const handleSuggestionClick = (suggestion: MapboxSuggestion) => {
    console.log("[v0] Suggestion clicked:", suggestion.place_name)
    onChange(suggestion.place_name)
    setShowSuggestions(false)

    if (onPlaceSelected) {
      onPlaceSelected({
        address: suggestion.place_name,
        coordinates: suggestion.center,
      })
    }
  }

  console.log(
    "[v0] Rendering - showSuggestions:",
    showSuggestions,
    "suggestions count:",
    suggestions.length,
    "isLoading:",
    isLoading,
  )

  return (
    <div ref={wrapperRef} className="relative flex-1">
      <input
        type="text"
        placeholder={placeholder}
        value={value}
        onChange={(e) => {
          console.log("[v0] Input onChange triggered:", e.target.value)
          onChange(e.target.value)
        }}
        onFocus={() => {
          console.log("[v0] Input focused")
          if (suggestions.length > 0) {
            setShowSuggestions(true)
          }
        }}
        className="w-full px-6 py-4 bg-background/50 border border-border rounded-xl text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary/50 transition-all text-lg backdrop-blur-sm"
      />

      {showSuggestions && suggestions.length > 0 && (
        <div className="absolute z-50 w-full mt-2 bg-background/95 backdrop-blur-md border border-border rounded-xl shadow-2xl overflow-hidden">
          {suggestions.map((suggestion, index) => (
            <button
              key={index}
              onClick={() => handleSuggestionClick(suggestion)}
              className="w-full px-6 py-3 text-left hover:bg-primary/10 transition-colors border-b border-border/50 last:border-b-0 text-foreground"
            >
              {suggestion.place_name}
            </button>
          ))}
        </div>
      )}

      {isLoading && value.length >= 3 && (
        <div className="absolute right-4 top-1/2 -translate-y-1/2">
          <div className="w-5 h-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
        </div>
      )}
    </div>
  )
}

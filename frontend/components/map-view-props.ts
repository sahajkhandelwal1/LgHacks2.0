export interface MapViewProps {
  routes: Array<{
    id: number
    type: "safest" | "balanced" | "fastest"
    color: string
    geometry: any
  }>
  selectedRoute: {
    id: number
    type: "safest" | "balanced" | "fastest"
    color: string
    geometry: any
  } | null
}

import type { Route } from "@/app/page"

type RouteInfoCardProps = {
  route: Route
}

const SparklesIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
    />
  </svg>
)

export default function RouteInfoCard({ route }: RouteInfoCardProps) {
  return (
    <div className="relative p-6 rounded-2xl bg-gradient-to-br from-white/10 to-white/5 backdrop-blur-md border border-white/10 shadow-xl">
      <div className="absolute inset-0 bg-gradient-to-br from-[#FFD60A]/5 to-transparent rounded-2xl" />

      <div className="relative z-10 space-y-4">
        <div className="flex items-center gap-3">
          <div className="w-1 h-8 rounded-full" style={{ backgroundColor: route.color }} />
          <h3 className="text-xl font-bold text-[#FFD60A] font-[family-name:var(--font-graffiti)]">Why This Route?</h3>
        </div>

        <p className="text-[#E2E8F0]/90 leading-relaxed">{route.explanation}</p>

        <div className="flex items-center gap-2 pt-3 border-t border-white/10">
          <SparklesIcon />
          <span className="text-sm text-[#E2E8F0]/70">AI-powered safety analysis</span>
        </div>
      </div>
    </div>
  )
}

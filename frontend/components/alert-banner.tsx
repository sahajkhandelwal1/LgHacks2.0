"use client"

type AlertBannerProps = {
  onClose: () => void
}

const AlertTriangleIcon = () => (
  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
    />
  </svg>
)

const XIcon = () => (
  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
  </svg>
)

export default function AlertBanner({ onClose }: AlertBannerProps) {
  return (
    <div className="relative border-b border-destructive/30 backdrop-blur-xl bg-destructive/10">
      <div className="absolute inset-0 bg-gradient-to-r from-destructive/10 via-transparent to-destructive/10" />

      <div className="relative max-w-7xl mx-auto flex items-center justify-between gap-4 px-6 py-4">
        <div className="flex items-center gap-4">
          <div className="flex-shrink-0 w-10 h-10 rounded-xl bg-destructive/20 flex items-center justify-center">
            <AlertTriangleIcon />
          </div>
          <div>
            <p className="text-sm text-foreground font-medium">High-risk area detected on fastest route</p>
            <p className="text-xs text-muted-foreground mt-0.5">
              Consider taking the safest route for optimal security
            </p>
          </div>
        </div>
        <button
          onClick={onClose}
          className="flex-shrink-0 w-8 h-8 rounded-lg hover:bg-white/10 flex items-center justify-center text-muted-foreground hover:text-foreground transition-all"
          aria-label="Close alert"
        >
          <XIcon />
        </button>
      </div>
    </div>
  )
}

export default function Header() {
  return (
    <header className="relative border-b border-border/50 backdrop-blur-xl bg-background/80">
      <div className="absolute inset-0 bg-gradient-to-r from-primary/5 via-transparent to-primary/5" />

      <div className="relative max-w-7xl mx-auto flex items-center justify-between py-6 px-6">
        <div className="flex items-center gap-4">
          <div className="relative group">
            {/* Animated glow effect */}
            <div className="absolute inset-0 bg-primary/30 blur-2xl rounded-full animate-pulse" />

            {/* Lighthouse beacon rays */}
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="absolute w-16 h-16 border-2 border-primary/20 rounded-full animate-ping" />
              <div
                className="absolute w-20 h-20 border border-primary/10 rounded-full animate-pulse"
                style={{ animationDelay: "0.5s" }}
              />
            </div>

            {/* Main logo container */}
            <div className="relative w-14 h-14 rounded-2xl bg-gradient-to-br from-primary via-primary to-primary/70 flex items-center justify-center shadow-2xl shadow-primary/50 group-hover:scale-105 transition-transform duration-300">
              <div className="absolute top-2 left-1/2 -translate-x-1/2 w-1.5 h-1.5 bg-primary-foreground rounded-full animate-pulse shadow-lg shadow-primary-foreground/50 z-20" />
              {/* </CHANGE> */}

              {/* Lighthouse SVG Icon */}
              <svg viewBox="0 0 24 24" fill="none" className="w-8 h-8 relative z-10" xmlns="http://www.w3.org/2000/svg">
                {/* Light beams */}
                <path
                  d="M12 2L10 6M12 2L14 6M12 2V6"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  className="text-primary-foreground/40 animate-pulse"
                />
                {/* Tower structure */}
                <path
                  d="M10 6L9 18H15L14 6"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="text-primary-foreground"
                  fill="currentColor"
                  fillOpacity="0.3"
                />
                {/* Base */}
                <path
                  d="M7 18H17L18 22H6L7 18Z"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="text-primary-foreground"
                  fill="currentColor"
                  fillOpacity="0.5"
                />
                {/* Horizontal bands */}
                <line
                  x1="9.5"
                  y1="10"
                  x2="14.5"
                  y2="10"
                  stroke="currentColor"
                  strokeWidth="1"
                  className="text-primary-foreground/60"
                />
                <line
                  x1="9.2"
                  y1="14"
                  x2="14.8"
                  y2="14"
                  stroke="currentColor"
                  strokeWidth="1"
                  className="text-primary-foreground/60"
                />
              </svg>
            </div>
          </div>
          {/* </CHANGE> */}

          <div>
            <h1 className="text-3xl font-bold text-primary font-[family-name:var(--font-graffiti)] tracking-wide">
              Pharos
            </h1>
            <p className="text-sm text-muted-foreground">Turning Darkness Into Direction   </p>
          </div>
        </div>

        <div className="hidden md:flex items-center gap-6 text-sm text-muted-foreground">
          <span className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-primary animate-pulse" />
            Live Safety Data
          </span>
        </div>
      </div>
    </header>
  )
}

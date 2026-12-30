import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { Menu, Moon, ShieldCheck, Sun, X } from "lucide-react";
import { useTheme } from "../../features/theme/ThemeContext";
import { useAnalysis } from "../../features/analysis/AnalysisContext";

const PRIMARY_LINKS = [
  { to: "/analyze", label: "Analyze" },
  { to: "/compare", label: "Compare" },
  { to: "/methodology", label: "Methodology" },
  { to: "/history", label: "History" },
  { to: "/about", label: "About" },
];

const ANALYSIS_SUBLINKS = [
  { to: "/results", label: "Overview" },
  { to: "/skills", label: "Skills & Keywords" },
  { to: "/improvements", label: "Improvements" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { theme, toggleTheme } = useTheme();
  const { currentAnalysis } = useAnalysis();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="flex min-h-screen flex-col bg-surface text-ink">
      <header className="sticky top-0 z-40 border-b border-line bg-card/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5 focus-visible:outline-none">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-navy text-white shadow-xs">
              <ShieldCheck className="h-5 w-5 text-emerald-400" />
            </span>
            <div className="leading-tight">
              <div className="text-sm font-bold tracking-tight text-ink">ATS Saathi</div>
              <div className="hidden text-[11px] text-muted sm:block">Real Scores. Honest Feedback.</div>
            </div>
          </Link>

          <nav className="hidden items-center gap-1 md:flex" aria-label="Main navigation">
            {PRIMARY_LINKS.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                className={({ isActive }) =>
                  `rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-subtle text-brand"
                      : "text-muted hover:bg-subtle hover:text-ink"
                  }`
                }
              >
                {link.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <NavLink
              to="/settings"
              className="hidden rounded-lg px-2.5 py-1.5 text-xs font-medium text-muted hover:bg-subtle hover:text-ink sm:inline-flex"
            >
              Settings
            </NavLink>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              className="flex h-9 w-9 items-center justify-center rounded-lg border border-line text-muted hover:bg-subtle hover:text-ink"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Link
              to="/analyze"
              className="hidden rounded-lg bg-brand px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-hover sm:inline-flex"
            >
              Start Analysis
            </Link>
            <button
              type="button"
              onClick={() => setMobileOpen((v) => !v)}
              aria-label="Toggle menu"
              className="flex h-9 w-9 items-center justify-center rounded-lg border border-line text-muted md:hidden"
            >
              {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {currentAnalysis ? (
          <div className="border-t border-line bg-subtle/60">
            <div className="mx-auto flex max-w-7xl items-center gap-1 overflow-x-auto px-4 py-1.5 sm:px-6">
              <span className="mr-2 shrink-0 text-[11px] font-semibold uppercase tracking-wider text-muted">
                Active Report:
              </span>
              {ANALYSIS_SUBLINKS.map((sub) => (
                <NavLink
                  key={sub.to}
                  to={sub.to}
                  className={({ isActive }) =>
                    `shrink-0 rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                      isActive ? "bg-card text-brand shadow-xs" : "text-muted hover:text-ink"
                    }`
                  }
                >
                  {sub.label}
                </NavLink>
              ))}
              <span className="ml-auto hidden shrink-0 text-xs font-medium text-muted sm:inline tabular-nums">
                {currentAnalysis.job_title} ({currentAnalysis.overall_score.toFixed(1)}/100)
              </span>
            </div>
          </div>
        ) : null}

        {mobileOpen ? (
          <nav className="border-t border-line bg-card px-4 py-3 md:hidden" aria-label="Mobile navigation">
            <div className="flex flex-col gap-1">
              {[...PRIMARY_LINKS, { to: "/settings", label: "Settings" }, { to: "/privacy", label: "Privacy" }].map(
                (link) => (
                  <NavLink
                    key={link.to}
                    to={link.to}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `rounded-lg px-3 py-2 text-sm font-medium ${
                        isActive ? "bg-subtle text-brand" : "text-ink hover:bg-subtle"
                      }`
                    }
                  >
                    {link.label}
                  </NavLink>
                )
              )}
            </div>
          </nav>
        ) : null}
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 sm:py-8 animate-fade-in">
        {children}
      </main>

      <footer className="border-t border-line bg-card">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-6 text-xs text-muted sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <span className="font-semibold text-ink">ATS Saathi</span> — Internal resume compatibility analysis. Not an official employer ATS score and does not guarantee shortlisting.
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <Link to="/methodology" className="hover:text-ink">Methodology</Link>
            <Link to="/privacy" className="hover:text-ink">Privacy Policy</Link>
            <Link to="/about" className="hover:text-ink">About</Link>
            <Link to="/settings" className="hover:text-ink">Settings</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

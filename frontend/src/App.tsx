import { Component, type ErrorInfo, type ReactNode } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "./features/theme/ThemeContext";
import { AuthProvider } from "./features/auth/AuthContext";
import { AnalysisProvider } from "./features/analysis/AnalysisContext";
import { AppShell } from "./components/layout/AppShell";
import { LandingPage } from "./pages/LandingPage";
import { AnalyzePage } from "./pages/AnalyzePage";
import { ResultsPage } from "./pages/ResultsPage";
import { SkillsPage } from "./pages/SkillsPage";
import { ImprovementsPage } from "./pages/ImprovementsPage";
import { ComparePage } from "./pages/ComparePage";
import { MethodologyPage } from "./pages/MethodologyPage";
import { HistoryPage } from "./pages/HistoryPage";
import { SettingsPage } from "./pages/SettingsPage";
import { PrivacyPage } from "./pages/PrivacyPage";
import { AboutPage } from "./pages/AboutPage";
import { NotFoundPage } from "./pages/NotFoundPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

class ErrorBoundary extends Component<{ children: ReactNode }, { hasError: boolean }> {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(_err: Error, _info: ErrorInfo) {
    // Error handled cleanly by fallback UI without leaking sensitive state.
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center bg-surface p-6 text-center text-ink">
          <h1 className="text-xl font-bold">Something went wrong</h1>
          <p className="mt-2 max-w-md text-sm text-muted">
            ATS Saathi encountered an unexpected interface error. Reload the page to continue.
          </p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="mt-5 rounded-lg bg-brand px-4 py-2 text-sm font-medium text-white"
          >
            Reload Application
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

export function App() {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <AuthProvider>
            <AnalysisProvider>
              <BrowserRouter>
                <AppShell>
                  <Routes>
                    <Route path="/" element={<LandingPage />} />
                    <Route path="/analyze" element={<AnalyzePage />} />
                    <Route path="/results" element={<ResultsPage />} />
                    <Route path="/skills" element={<SkillsPage />} />
                    <Route path="/improvements" element={<ImprovementsPage />} />
                    <Route path="/compare" element={<ComparePage />} />
                    <Route path="/methodology" element={<MethodologyPage />} />
                    <Route path="/history" element={<HistoryPage />} />
                    <Route path="/settings" element={<SettingsPage />} />
                    <Route path="/privacy" element={<PrivacyPage />} />
                    <Route path="/about" element={<AboutPage />} />
                    <Route path="*" element={<NotFoundPage />} />
                  </Routes>
                </AppShell>
              </BrowserRouter>
            </AnalysisProvider>
          </AuthProvider>
        </ThemeProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}

export default App;

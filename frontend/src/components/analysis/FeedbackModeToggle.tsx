import { Flame, Shield } from "lucide-react";
import type { FeedbackLanguage, FeedbackMode } from "../../types/api";

export function FeedbackModeToggle({
  mode,
  language,
  disabled,
  onModeChange,
  onLanguageChange,
}: {
  mode: FeedbackMode;
  language: FeedbackLanguage;
  disabled?: boolean;
  onModeChange: (mode: FeedbackMode) => void;
  onLanguageChange?: (lang: FeedbackLanguage) => void;
}) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <div
        className="inline-flex rounded-lg border border-line bg-subtle p-0.5"
        role="group"
        aria-label="Feedback tone mode"
      >
        <button
          type="button"
          disabled={disabled}
          onClick={() => onModeChange("standard")}
          className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
            mode === "standard"
              ? "bg-card text-ink shadow-xs"
              : "text-muted hover:text-ink"
          }`}
        >
          <Shield className="h-3.5 w-3.5 text-brand" />
          Standard
        </button>
        <button
          type="button"
          disabled={disabled}
          onClick={() => onModeChange("no_sugarcoat")}
          className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
            mode === "no_sugarcoat"
              ? "bg-navy text-white shadow-xs"
              : "text-muted hover:text-ink"
          }`}
        >
          <Flame className="h-3.5 w-3.5 text-amber-400" />
          No Sugarcoat
        </button>
      </div>

      {onLanguageChange ? (
        <select
          aria-label="Feedback language"
          value={language}
          disabled={disabled}
          onChange={(e) => onLanguageChange(e.target.value as FeedbackLanguage)}
          className="rounded-lg border border-line bg-card px-2.5 py-1.5 text-xs font-medium text-ink focus:outline-none focus:ring-2 focus:ring-brand/50"
        >
          <option value="en">English</option>
          <option value="hinglish">Hinglish</option>
          <option value="hi">Hindi (हिन्दी)</option>
        </select>
      ) : null}
    </div>
  );
}

import { createContext, useCallback, useContext, useState, type ReactNode } from "react";
import type {
  AnalysisRequest,
  AnalysisResponse,
  FeedbackLanguage,
  FeedbackMode,
  ProfileMode,
} from "../../types/api";
import { api } from "../../services/api";

interface StoredInputs {
  resumeText: string;
  jdText: string;
  jobTitle?: string;
  companyName?: string;
  profileMode: ProfileMode;
  feedbackMode: FeedbackMode;
  feedbackLanguage: FeedbackLanguage;
  resumeMeta?: Record<string, unknown> | null;
}

interface AnalysisContextValue {
  currentAnalysis: AnalysisResponse | null;
  lastInputs: StoredInputs | null;
  isSwitchingMode: boolean;
  setAnalysisResult: (result: AnalysisResponse, inputs?: StoredInputs) => void;
  clearAnalysis: () => void;
  switchFeedbackMode: (mode: FeedbackMode, language?: FeedbackLanguage) => Promise<void>;
  customWeights: Record<string, number> | null;
  setCustomWeights: (weights: Record<string, number> | null) => void;
}

const AnalysisContext = createContext<AnalysisContextValue | null>(null);
const SESSION_RESULT_KEY = "ats_saathi_session_result";
const WEIGHTS_KEY = "ats_saathi_custom_weights";

export function AnalysisProvider({ children }: { children: ReactNode }) {
  const [currentAnalysis, setCurrentAnalysis] = useState<AnalysisResponse | null>(() => {
    try {
      const raw = sessionStorage.getItem(SESSION_RESULT_KEY);
      return raw ? (JSON.parse(raw) as AnalysisResponse) : null;
    } catch {
      return null;
    }
  });
  const [lastInputs, setLastInputs] = useState<StoredInputs | null>(null);
  const [isSwitchingMode, setIsSwitchingMode] = useState(false);
  const [customWeights, setCustomWeightsState] = useState<Record<string, number> | null>(() => {
    try {
      const raw = localStorage.getItem(WEIGHTS_KEY);
      return raw ? (JSON.parse(raw) as Record<string, number>) : null;
    } catch {
      return null;
    }
  });

  const setCustomWeights = useCallback((weights: Record<string, number> | null) => {
    setCustomWeightsState(weights);
    try {
      if (weights) localStorage.setItem(WEIGHTS_KEY, JSON.stringify(weights));
      else localStorage.removeItem(WEIGHTS_KEY);
    } catch {
      // ignore
    }
  }, []);

  const setAnalysisResult = useCallback((result: AnalysisResponse, inputs?: StoredInputs) => {
    setCurrentAnalysis(result);
    if (inputs) setLastInputs(inputs);
    try {
      // Stored strictly in browser sessionStorage for current tab convenience (never sent to server DB).
      sessionStorage.setItem(SESSION_RESULT_KEY, JSON.stringify(result));
    } catch {
      // ignore quota errors
    }
  }, []);

  const clearAnalysis = useCallback(() => {
    setCurrentAnalysis(null);
    setLastInputs(null);
    try {
      sessionStorage.removeItem(SESSION_RESULT_KEY);
    } catch {
      // ignore
    }
  }, []);

  const switchFeedbackMode = useCallback(
    async (mode: FeedbackMode, language?: FeedbackLanguage) => {
      if (!currentAnalysis) return;
      const targetLang = language ?? currentAnalysis.feedback.language;
      if (lastInputs) {
        setIsSwitchingMode(true);
        try {
          const payload: AnalysisRequest = {
            resume_text: lastInputs.resumeText,
            jd_text: lastInputs.jdText,
            job_title: lastInputs.jobTitle || null,
            company_name: lastInputs.companyName || null,
            profile_mode: lastInputs.profileMode,
            feedback_mode: mode,
            feedback_language: targetLang,
            custom_weights: customWeights,
            resume_meta: lastInputs.resumeMeta || null,
            use_semantic_model: true,
            use_ollama: false,
          };
          const updated = await api.analyze(payload);
          setAnalysisResult(updated, { ...lastInputs, feedbackMode: mode, feedbackLanguage: targetLang });
        } finally {
          setIsSwitchingMode(false);
        }
      } else {
        // Fallback if user refreshed results tab without re-submitting raw text.
        setAnalysisResult({
          ...currentAnalysis,
          feedback: { ...currentAnalysis.feedback, mode, language: targetLang },
        });
      }
    },
    [currentAnalysis, customWeights, lastInputs, setAnalysisResult]
  );

  return (
    <AnalysisContext.Provider
      value={{
        currentAnalysis,
        lastInputs,
        isSwitchingMode,
        setAnalysisResult,
        clearAnalysis,
        switchFeedbackMode,
        customWeights,
        setCustomWeights,
      }}
    >
      {children}
    </AnalysisContext.Provider>
  );
}

export function useAnalysis() {
  const ctx = useContext(AnalysisContext);
  if (!ctx) throw new Error("useAnalysis must be used within AnalysisProvider");
  return ctx;
}

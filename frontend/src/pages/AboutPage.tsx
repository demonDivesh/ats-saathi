import { Link } from "react-router-dom";
import { Card, Button } from "../components/ui/Primitives";

export function AboutPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-ink">About ATS Saathi</h1>
        <p className="mt-1 text-sm text-muted">Real Scores. Honest Feedback. Better Opportunities.</p>
      </div>

      <Card className="space-y-4 text-sm leading-relaxed text-muted">
        <p>
          ATS Saathi is a free, privacy-conscious resume intelligence platform built for students, freshers, experienced engineers, and career switchers who want honest diagnostics instead of black-box percentages or generic AI fluff.
        </p>
        <p>
          Every score produced by ATS Saathi is deterministic, reproducible, and backed by an explicit audit trail explaining where points were earned or lost. Switching between constructive Standard Mode and blunt No Sugarcoat Mode changes only how feedback is communicated — never the score itself.
        </p>
        <p>
          Core functionality relies exclusively on open-source, CPU-friendly parsing and NLP libraries (pdfplumber, pypdf, python-docx, RapidFuzz, Scikit-learn TF-IDF, ReportLab) with optional support for local MiniLM embeddings, spaCy, Tesseract OCR, and local Ollama inference.
        </p>
        <div className="pt-2">
          <Link to="/analyze">
            <Button>Analyze Your Resume</Button>
          </Link>
        </div>
      </Card>
    </div>
  );
}

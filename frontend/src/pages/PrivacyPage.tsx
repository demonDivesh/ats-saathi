import { Card } from "../components/ui/Primitives";

export function PrivacyPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-ink">Privacy Policy</h1>
        <p className="mt-1 text-sm text-muted">Last updated: December 30, 2026 · Policy v1.0.0</p>
      </div>

      <Card className="space-y-4 text-sm leading-relaxed text-muted">
        <section>
          <h2 className="text-base font-semibold text-ink">1. Sensitive Document Handling</h2>
          <p className="mt-1">
            ATS Saathi treats resumes as sensitive personal documents. Uploaded PDF, DOCX, and TXT files are validated for file type, size, magic bytes, and archive safety, then parsed in memory and discarded immediately after extraction.
          </p>
        </section>
        <section>
          <h2 className="text-base font-semibold text-ink">2. No Default Storage or External AI Sharing</h2>
          <p className="mt-1">
            Guest resume analysis works without registration and does not store uploaded resumes or job descriptions on the server. Resume content is never transmitted to OpenAI, Anthropic, Gemini, or any external AI API.
          </p>
        </section>
        <section>
          <h2 className="text-base font-semibold text-ink">3. Logging & Minimal Metadata</h2>
          <p className="mt-1">
            Structured server logs record only operational metadata such as HTTP method, route path, duration, and request IDs. Full resume text, email addresses, and phone numbers are never logged.
          </p>
        </section>
        <section>
          <h2 className="text-base font-semibold text-ink">4. Optional Accounts & Consent</h2>
          <p className="mt-1">
            If you voluntarily create an account, ATS Saathi stores only your account email, display name, hashed password (PBKDF2-HMAC-SHA256), and explicit consent records. Saving an analysis snapshot requires explicit consent per save, stores structured scoring output without raw resume text, and can be deleted at any time from History or Settings.
          </p>
        </section>
        <section>
          <h2 className="text-base font-semibold text-ink">5. Local Browser Storage</h2>
          <p className="mt-1">
            Your latest active analysis stays in browser <code>sessionStorage</code> so you can switch smoothly between Overview, Skills, and Improvements tabs. Theme preference and custom weights use <code>localStorage</code>. You can clear them at any time in Settings.
          </p>
        </section>
      </Card>
    </div>
  );
}

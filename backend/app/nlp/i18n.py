"""Multilingual deterministic feedback templates for English, Hindi, and Hinglish."""

CLASSIFICATION_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "Excellent Match": "Excellent Match",
        "Strong Match": "Strong Match",
        "Good Match": "Good Match",
        "Needs Improvement": "Needs Improvement",
        "Weak Match": "Weak Match",
        "Poor Match": "Poor Match",
    },
    "hi": {
        "Excellent Match": "उत्कृष्ट मिलान (Excellent Match)",
        "Strong Match": "मजबूत मिलान (Strong Match)",
        "Good Match": "अच्छा मिलान (Good Match)",
        "Needs Improvement": "सुधार की आवश्यकता (Needs Improvement)",
        "Weak Match": "कमजोर मिलान (Weak Match)",
        "Poor Match": "बहुत कमजोर मिलान (Poor Match)",
    },
    "hinglish": {
        "Excellent Match": "Excellent Match (Bahut Strong Alignment)",
        "Strong Match": "Strong Match (Achha Fit)",
        "Good Match": "Good Match (Solid Base, Thodi Polish Chahiye)",
        "Needs Improvement": "Needs Improvement (Important Gaps Hai)",
        "Weak Match": "Weak Match (Kamzor Alignment)",
        "Poor Match": "Poor Match (Bahut Bada Gap Hai)",
    },
}


def build_verdict(
    *,
    language: str,
    mode: str,
    classification: str,
    score: float,
    role_label: str,
    matched_list: list[str],
    missing_mandatory: list[str],
    weak_evidence_skills: list[str],
    exp_gap_note: str | None,
) -> tuple[str, str]:
    """Return (headline, detailed_narrative) in the requested language and tone."""
    matched_str = ", ".join(matched_list[:5]) if matched_list else "few core technical skills"
    missing_str = ", ".join(missing_mandatory[:4]) if missing_mandatory else ""
    weak_str = ", ".join(weak_evidence_skills[:4]) if weak_evidence_skills else ""

    if language == "hi":
        if mode == "no_sugarcoat":
            headline = f"{role_label} के लिए आपका रेज़्यूमे अभी {classification} ({score:.0f}/100) है।"
            parts = [headline]
            if missing_str:
                parts.append(
                    f"भले ही {matched_str} रेज़्यूमे में मौजूद हैं, लेकिन जॉब डिस्क्रिप्शन की अनिवार्य जरूरतें ({missing_str}) पर्याप्त रूप से दिखाई नहीं दे रही हैं।"
                )
            if weak_str:
                parts.append(
                    f"ये कौशल केवल लिस्ट किए गए हैं, लेकिन प्रोजेक्ट या अनुभव में साबित नहीं किए गए: {weak_str}।"
                )
            if exp_gap_note:
                parts.append(exp_gap_note)
            parts.append("आवेदन से पहले नीचे दिए गए प्राथमिकता वाले सुधारों पर काम करें। ये सिर्फ आंतरिक तुलनात्मक स्कोर है, चयन की गारंटी नहीं।")
            return headline, " ".join(parts)
        headline = f"{role_label} के लिए विश्लेषण: {classification} ({score:.0f}/100)"
        parts = [f"आपका रेज़्यूमे {matched_str} में अच्छा आधार दिखाता है।"]
        if missing_str:
            parts.append(f"प्राथमिक सुधार के लिए इन अनिवार्य स्किल्स पर वास्तविक अनुभव या सीख जोड़ें: {missing_str}।")
        if weak_str:
            parts.append(f"इन स्किल्स को प्रोजेक्ट बुलेट पॉइंट्स में स्पष्ट उदाहरणों से मजबूत करें: {weak_str}।")
        if exp_gap_note:
            parts.append(exp_gap_note)
        return headline, " ".join(parts)

    if language == "hinglish":
        if mode == "no_sugarcoat":
            headline = f"Seedhi baat: {role_label} ke liye aapka resume abhi {classification} ({score:.0f}/100) hai."
            parts = [headline]
            if missing_str:
                parts.append(
                    f"Haan, {matched_str} dikh raha hai, lekin JD ki mandatory requirements ({missing_str}) clearly covered nahi hain."
                )
            if weak_str:
                parts.append(
                    f"Ye skills sirf Skills section mein likhi hain, projects ya work experience mein prove nahi hui hain: {weak_str}."
                )
            if exp_gap_note:
                parts.append(exp_gap_note)
            parts.append(
                "Sirf keywords daalne se kaam nahi chalega — asli project evidence aur testing/impact dikhao. Ye official employer ATS score nahi hai."
            )
            return headline, " ".join(parts)
        headline = f"{role_label} Review: {classification} ({score:.0f}/100)"
        parts = [f"Aapka resume {matched_str} ke around achha foundation dikhata hai."]
        if missing_str:
            parts.append(f"In mandatory gaps par focus karo: {missing_str} (sirf wahi add karna jo genuinely aata hai).")
        if weak_str:
            parts.append(f"In skills ke liye concrete project ya internship examples add karo: {weak_str}.")
        if exp_gap_note:
            parts.append(exp_gap_note)
        return headline, " ".join(parts)

    # Default: English
    if mode == "no_sugarcoat":
        headline = f"Your resume is currently a {classification.lower()} ({score:.0f}/100) for {role_label}."
        parts = [headline]
        if missing_str:
            parts.append(
                f"Although {matched_str} {'is' if len(matched_list) == 1 else 'are'} present, the job description requires {missing_str}, which is not sufficiently demonstrated in your resume."
            )
        elif score >= 80:
            parts.append(
                f"Core mandatory requirements around {matched_str} are covered, though targeted evidence refinements can still strengthen recruiter clarity."
            )
        if weak_str:
            parts.append(
                f"Several skills appear only as listed labels without implementation evidence in projects or experience: {weak_str}."
            )
        if exp_gap_note:
            parts.append(exp_gap_note)
        if score < 70:
            parts.append(
                "Your project and experience descriptions need stronger technical evidence before this reads as a competitive application. Do not add skills you cannot defend in an interview."
            )
        return headline, " ".join(parts)

    # Standard Mode
    headline = f"{classification} ({score:.0f}/100) for {role_label}"
    parts = [f"Your resume shows relevant alignment with {matched_str}."]
    if missing_str:
        parts.append(
            f"The highest-value opportunity to improve is addressing these missing mandatory requirements: {missing_str} (only include skills you genuinely possess)."
        )
    if weak_str:
        parts.append(
            f"Consider strengthening evidence for {weak_str} by showing how you applied them in specific projects, coursework, or roles."
        )
    if exp_gap_note:
        parts.append(exp_gap_note)
    if not missing_str and not weak_str:
        parts.append("Focus next on sharpening clarity, measurable outcomes, and role-specific phrasing.")
    return headline, " ".join(parts)

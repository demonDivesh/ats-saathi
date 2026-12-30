# Scoring Methodology (v1.0.0)

ATS Saathi scores are **application-defined internal compatibility indicators**, not official employer ATS scores, and do not guarantee shortlisting or interviews.

## Category Weights

| Category | Weight | Rationale |
|---|---:|---|
| Technical & Role-Specific Skill Matching | 30% | Prioritizes mandatory (75%) over preferred (25%) skills; rewards demonstrated project/work usage (100%) over listed-only skills (72%). |
| Keyword Relevance | 20% | Measures coverage of high-signal JD unigrams and bigrams while filtering stop words and penalizing excessive repetition. |
| Experience & Eligibility Relevance | 20% | Adapts to student, fresher, experienced, and career switcher modes; never penalizes freshers on fresher-friendly JDs while still flagging unmet explicit year requirements. |
| Semantic Relevance | 15% | TF-IDF cosine similarity (Level 1) or blended MiniLM embeddings (Level 2 when available). |
| ATS Formatting & Readability | 10% | Distinguishes confirmed parsing failures (scanned PDF, unreadable glyphs, missing email) from potential risks (multi-column layout, tables, unusual headings). |
| Resume Completeness | 5% | Confirms presence of profile-appropriate core sections, contact details, links, and outcomes. |

## Normalization & Determinism

- Identical inputs and configuration produce identical scores.
- When a category cannot reasonably be evaluated (for example, a JD with no extractable technical skills), its weight is redistributed proportionally across the remaining active categories, and the unavailable evidence is disclosed explicitly.
- Repeated skill mentions are deduplicated and checked against anti-stuffing thresholds.
- Distinct technologies (e.g., Java vs JavaScript, React vs React Native, C vs C++ vs C#) are explicitly separated.
- All category and overall scores are clamped to `[0, 100]`.

## Internal Compatibility Bands

- 90–100: Excellent Match
- 80–89: Strong Match
- 70–79: Good Match
- 60–69: Needs Improvement
- 40–59: Weak Match
- 0–39: Poor Match

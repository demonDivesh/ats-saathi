import { z } from "zod";

export const analyzeFormSchema = z.object({
  resumeText: z
    .string()
    .trim()
    .min(20, "Please upload a resume or paste at least 20 characters of resume text."),
  jdText: z
    .string()
    .trim()
    .min(20, "Please upload a job description or paste at least 20 characters."),
  jobTitle: z.string().max(200).optional(),
  companyName: z.string().max(160).optional(),
  profileMode: z.enum(["auto", "student", "fresher", "experienced", "career_switcher"]),
  feedbackMode: z.enum(["standard", "no_sugarcoat"]),
  feedbackLanguage: z.enum(["en", "hi", "hinglish"]),
});

export type AnalyzeFormValues = z.infer<typeof analyzeFormSchema>;

export const compareFormSchema = z.object({
  originalText: z.string().trim().min(20, "Provide the original resume text (at least 20 characters)."),
  improvedText: z.string().trim().min(20, "Provide the improved resume text (at least 20 characters)."),
  jdText: z.string().trim().min(20, "Provide the target job description (at least 20 characters)."),
  jobTitle: z.string().max(200).optional(),
  profileMode: z.enum(["auto", "student", "fresher", "experienced", "career_switcher"]),
  feedbackMode: z.enum(["standard", "no_sugarcoat"]),
  feedbackLanguage: z.enum(["en", "hi", "hinglish"]),
});

export type CompareFormValues = z.infer<typeof compareFormSchema>;

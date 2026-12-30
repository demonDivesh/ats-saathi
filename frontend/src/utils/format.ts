export function scoreTone(score: number): {
  stroke: string;
  text: string;
  badgeBg: string;
  badgeText: string;
} {
  if (score >= 80) {
    return {
      stroke: "#15803d",
      text: "text-emerald-700 dark:text-emerald-400",
      badgeBg: "bg-emerald-50 border-emerald-200 dark:bg-emerald-950/50 dark:border-emerald-800",
      badgeText: "text-emerald-800 dark:text-emerald-300",
    };
  }
  if (score >= 60) {
    return {
      stroke: "#b45309",
      text: "text-amber-700 dark:text-amber-400",
      badgeBg: "bg-amber-50 border-amber-200 dark:bg-amber-950/50 dark:border-amber-800",
      badgeText: "text-amber-800 dark:text-amber-300",
    };
  }
  return {
    stroke: "#b91c1c",
    text: "text-red-700 dark:text-red-400",
    badgeBg: "bg-red-50 border-red-200 dark:bg-red-950/50 dark:border-red-800",
    badgeText: "text-red-800 dark:text-red-300",
  };
}

export function priorityBadgeClass(priority: string): string {
  switch (priority.toLowerCase()) {
    case "critical":
      return "bg-red-50 text-red-800 border-red-200 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800";
    case "high":
      return "bg-amber-50 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800";
    case "medium":
      return "bg-blue-50 text-blue-800 border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800";
    default:
      return "bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700";
  }
}

export function formatCategoryName(category: string): string {
  return category
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function formatDateShort(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

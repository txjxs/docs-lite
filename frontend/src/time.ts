// Backend timestamps may lack a timezone (SQLite); they are always UTC.
export function parseUtc(iso: string): Date {
  return new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");
}

export function timeAgo(iso: string): string {
  const s = Math.round((Date.now() - parseUtc(iso).getTime()) / 1000);
  if (s < 45) return "just now";
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h} h ago`;
  return parseUtc(iso).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

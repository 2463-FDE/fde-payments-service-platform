export function shortId(value: string): string {
  const parts = value.split(":");
  const tail = parts.at(-1) ?? value;
  return tail.length > 16 ? `${tail.slice(0, 7)}…${tail.slice(-5)}` : tail;
}

export function timeLabel(value: string): string {
  return new Intl.DateTimeFormat("en-US", {
    hour: "numeric",
    minute: "2-digit",
    second: "2-digit",
  }).format(new Date(value));
}

export function stateLabel(value: string): string {
  return value.replaceAll("-", " ");
}

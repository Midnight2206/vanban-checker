/** Countdown copy and which rules run when the editor closes. */

export function formatIdleCountdown(remainingSeconds: number): string {
  const total = Math.max(0, Math.ceil(remainingSeconds));
  const minutes = Math.floor(total / 60);
  const seconds = total % 60;
  return `Đóng sau ${minutes}:${seconds.toString().padStart(2, "0")}`;
}

export function editorShouldClose(phase: string): boolean {
  return phase === "due" || phase === "closed";
}

export function rulesForEditedFile(selected: string[], fixable: string[], hadResult: boolean): string[] {
  const unique: string[] = [];
  for (const id of fixable) {
    if (!unique.includes(id)) unique.push(id);
  }
  if (!hadResult) return unique;
  const allowed = new Set(unique);
  return selected.filter((id) => allowed.has(id));
}

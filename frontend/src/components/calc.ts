/** Splits a worked-maths string into steps, each with its result when it has one. */
export function calcLines(text: string): { expr: string; result?: string }[] {
  return text
    .split(/;\s+|\.\s+(?=[A-Z(])/)
    .map((step) => step.trim().replace(/\.$/, ""))
    .filter(Boolean)
    .map((step) => {
      const pretty = step
        .replace(/(^|\s)x(?=\s)/g, "$1×")
        .replaceAll(" - ", " − ")
        .replaceAll(" / ", " ÷ ");
      const at = pretty.lastIndexOf(" = ");
      return at < 0 ? { expr: pretty } : { expr: pretty.slice(0, at), result: pretty.slice(at + 3) };
    });
}

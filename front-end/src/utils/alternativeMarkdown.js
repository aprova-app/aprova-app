export function alternativeMarkdown(text) {
  if (typeof text !== "string") return "";
  // Um numero seguido de ponto pode ser interpretado como lista vazia.
  return /^\s*\d+[.)]\s*$/.test(text)
    ? text.replace(/([.)])(\s*)$/, "\\$1$2")
    : text;
}

// Convertit le texte du résumé en HTML SÛR :
// 1) on échappe tout le HTML (le texte vient d'un document uploadé) ;
// 2) on convertit ensuite quelques marques markdown : "## Titre" et "**gras**".
export function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function renderSummary(text) {
  return escapeHtml(text)
    .replace(/^##\s+(.+)(\n|$)/gm, "<h2>$1</h2>")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
}

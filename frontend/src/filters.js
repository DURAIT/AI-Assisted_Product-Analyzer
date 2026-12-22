export const RATINGS = [0, 3, 3.5, 4, 4.5];

export const BUDGET_PRESETS = [500, 1000, 5000, 15000, 30000, 60000];

// Turn the selections into a readable sentence the AI can use as extra requirements.
export function filtersToText(selected) {
  return Object.entries(selected)
    .filter(([, vals]) => vals.length)
    .map(([k, vals]) => `${k}: ${vals.join(", ")}`)
    .join(". ");
}

export function selectedValues(selected) {
  return Object.values(selected).flat();
}

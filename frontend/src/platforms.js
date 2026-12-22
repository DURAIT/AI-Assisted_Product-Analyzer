export const PLATFORMS_BY_CATEGORY = {
  product: ["amazon", "flipkart", "google"],
  food: ["zomato", "swiggy"],
  grocery: ["zepto", "blinkit", "swiggy", "amazon", "flipkart", "google"],
  medicine: ["pharmeasy", "1mg", "apollo", "amazon", "google"],
  dress: ["myntra", "ajio", "amazon", "flipkart", "google"],
};

export const PLATFORM_LABELS = {
  amazon: "Amazon",
  flipkart: "Flipkart",
  google: "Google",
  zomato: "Zomato",
  swiggy: "Swiggy",
  zepto: "Zepto",
  blinkit: "Blinkit",
  pharmeasy: "PharmEasy",
  "1mg": "1mg",
  apollo: "Apollo",
  myntra: "Myntra",
  ajio: "Ajio",
};

export const CATEGORY_META = {
  product: { label: "Product", icon: "💻" },
  food: { label: "Food", icon: "🍛" },
  grocery: { label: "Grocery", icon: "🛒" },
  medicine: { label: "Medicine", icon: "💊" },
  dress: { label: "Dress", icon: "👗" },
};

export function platformsFor(category) {
  return PLATFORMS_BY_CATEGORY[category] || PLATFORMS_BY_CATEGORY.product;
}

export function platformLabel(id) {
  return PLATFORM_LABELS[id] || (id ? id[0].toUpperCase() + id.slice(1) : "");
}

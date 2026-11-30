// Filter definitions per category. Every option is a multi-select chip.
export const CATEGORIES = [
  { id: "product", label: "Electronics & Products", icon: "💻" },
  { id: "food", label: "Food", icon: "🍛" },
  { id: "grocery", label: "Grocery", icon: "🛒" },
  { id: "medicine", label: "Medicine", icon: "💊" },
  { id: "dress", label: "Dress & Fashion", icon: "👗" },
];

export const FILTERS = {
  product: [
    { key: "Brand", options: ["Apple", "Samsung", "Xiaomi", "OnePlus", "HP", "Dell", "Lenovo", "Asus", "LG", "Sony", "Boat", "Realme"] },
    { key: "RAM", options: ["4 GB", "6 GB", "8 GB", "12 GB", "16 GB", "32 GB"] },
    { key: "Storage", options: ["64 GB", "128 GB", "256 GB", "512 GB", "1 TB"] },
    { key: "Screen size", options: ["Under 6 inch", "6–6.5 inch", "13–14 inch", "15–16 inch", "32–43 inch", "50 inch+"] },
    { key: "Colour", options: ["Black", "White", "Silver", "Blue", "Grey", "Gold"] },
    { key: "Usage", options: ["Gaming", "Office / Study", "Photography", "Travel", "Home use", "Gift"] },
    { key: "Features", options: ["5G", "Fast charging", "Long battery", "Energy efficient", "Warranty 2+ yrs", "No-cost EMI"] },
  ],
  food: [
    { key: "Diet", options: ["Veg", "Non-veg", "Vegan", "Egg", "Jain"] },
    { key: "Cuisine", options: ["South Indian", "North Indian", "Chinese", "Biryani", "Pizza", "Burger", "Desserts", "Healthy"] },
    { key: "Spice level", options: ["Mild", "Medium", "Spicy", "Extra spicy"] },
    { key: "Serves", options: ["1 person", "2 people", "3–4 people", "Party (5+)"] },
    { key: "Meal", options: ["Breakfast", "Lunch", "Snacks", "Dinner"] },
    { key: "Preference", options: ["Fastest delivery", "Highly rated", "Offers / discounts", "Bestseller"] },
  ],
  grocery: [
    { key: "Type", options: ["Rice & grains", "Dairy", "Oil & ghee", "Vegetables", "Fruits", "Snacks", "Beverages", "Pulses"] },
    { key: "Pack size", options: ["250 g", "500 g", "1 kg", "5 kg", "10 kg+", "1 L", "5 L"] },
    { key: "Quality", options: ["Organic", "Premium", "Local / farm fresh", "Branded only"] },
    { key: "Delivery", options: ["Under 15 min", "Under 1 hour", "Same day", "Scheduled"] },
  ],
  medicine: [
    { key: "Form", options: ["Tablet", "Syrup", "Capsule", "Ointment", "Drops", "Injection"] },
    { key: "Strength", options: ["250 mg", "500 mg", "650 mg", "1 g"] },
    { key: "Pack size", options: ["Strip of 10", "Strip of 15", "Bottle", "Pack of 30"] },
    { key: "Type", options: ["Prescription (Rx)", "Over the counter", "Generic", "Ayurvedic", "Vitamins"] },
    { key: "Preference", options: ["Lowest price", "Trusted brand", "Fastest delivery", "Discount"] },
  ],
  dress: [
    { key: "For", options: ["Women", "Men", "Kids", "Unisex"] },
    { key: "Size", options: ["XS", "S", "M", "L", "XL", "XXL", "Free size"] },
    { key: "Colour", options: ["Black", "White", "Red", "Blue", "Green", "Yellow", "Pink", "Maroon"] },
    { key: "Fabric", options: ["Cotton", "Silk", "Linen", "Denim", "Georgette", "Polyester"] },
    { key: "Occasion", options: ["Casual", "Formal", "Party", "Wedding", "Festive", "Sports"] },
    { key: "Fit", options: ["Regular", "Slim", "Loose", "Oversized"] },
  ],
};

export const RATINGS = [0, 3, 3.5, 4, 4.5];

// Turn the selections into a readable sentence the AI can use as extra requirements.
export function filtersToText(selected) {
  return Object.entries(selected)
    .filter(([, vals]) => vals.length)
    .map(([k, vals]) => `${k}: ${vals.join(", ")}`)
    .join(". ");
}

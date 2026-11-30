import { useState } from "react";

// Shows the product photo; swaps to the offline placeholder if the photo is missing or blocked.
export default function ProductImage({ item, className }) {
  const [failed, setFailed] = useState(false);
  const src = failed || !item.image_url ? item.fallback_image_url : item.image_url;
  return (
    <img className={className} src={src} alt={item.title} loading="lazy" referrerPolicy="no-referrer"
      onError={() => setFailed(true)} />
  );
}

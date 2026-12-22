import { useState } from "react";

export default function ProductImage({ item, className }) {
  const [failed, setFailed] = useState(false);
  const src = failed || !item?.image_url ? item?.fallback_image_url : item.image_url;
  return (
    <img className={className} src={src} alt={item?.title || "Product"} loading="lazy" referrerPolicy="no-referrer"
      onError={() => setFailed(true)} />
  );
}

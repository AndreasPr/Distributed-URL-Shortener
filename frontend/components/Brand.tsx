// Literal SVG paint fallbacks also work in standalone icons and next/og.
export const brand = {
  blue: "#1d4ed8",
  white: "#ffffff",
  night: "#07080c",
  sky: "#93c5fd",
};

// QR output colors are user choices independent of the current UI theme.
export const qrInk = { Black: "#000000", Forest: "#065f46", Violet: "#6d28d9" };

export function BrandMark({
  small = false,
  size = small ? 24 : 32,
}: {
  small?: boolean;
  size?: number;
}) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      data-brand-mark=""
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
    >
      <rect width="32" height="32" rx="8" fill={brand.blue} />
      <g
        transform="translate(7 7) scale(.75)"
        stroke={brand.white}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <circle cx="6" cy="6" r="3" />
        <circle cx="18" cy="18" r="3" />
        <path d="M8.5 7.5L15.5 14.5" />
        <path d="M14 6H18V10" />
        <path d="M10 18H6V14" />
      </g>
    </svg>
  );
}

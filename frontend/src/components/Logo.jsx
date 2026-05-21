export default function Logo({ size = "md" }) {
  const fontSize = size === "lg" ? "1.75rem" : "1.15rem";
  const iconSize = size === "lg" ? 28 : 20;
  return (
    <span className="qp-logo" style={{ fontSize }}>
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 24 24"
        width={iconSize}
        height={iconSize}
        fill="#facc15"
        stroke="#eab308"
        strokeWidth="1"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M13 2 L4 14 L11 14 L9 22 L20 9 L13 9 Z" />
      </svg>
      <span className="qp-logo__text">Quickpost</span>
    </span>
  );
}

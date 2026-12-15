export function Mark({ small = false }: { small?: boolean }) {
  return (
    <span
      className={`grid place-items-center bg-blue-600 text-white shadow-xs group-hover:bg-blue-700 ${small ? "rounded-md size-6" : "rounded-lg size-8"}`}
    >
      <svg
        aria-hidden="true"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        className={small ? "size-3.5" : "size-4.5"}
      >
        <circle cx="6" cy="6" r="3" />
        <circle cx="18" cy="18" r="3" />
        <path d="M8.5 7.5L15.5 14.5" />
        <path
          className="text-blue-600 dark:text-blue-400"
          d="M14 6H18V10M10 18H6V14"
        />
      </svg>
    </span>
  );
}

/** Two supports and a span: opportunity on one side, capability on the other. */
export function BrandMark({ className = 'h-9 w-9' }: { className?: string }) {
  return (
    <span className={`inline-flex shrink-0 items-center justify-center rounded-md bg-airos-navy text-white dark:bg-site-accent dark:text-site-onaccent ${className}`}>
      <svg viewBox="0 0 32 32" className="h-[60%] w-[60%]" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" aria-hidden="true">
        <path d="M4 23V13M28 23V13M4 17c5 0 8-5 12-5s7 5 12 5M16 12v11" />
      </svg>
    </span>
  );
}

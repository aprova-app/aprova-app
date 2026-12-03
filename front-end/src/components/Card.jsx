export default function Card({ children, className = "" }) {
  return (
    <div
      className={`rounded-3xl border border-brand-border shadow-sm hover:shadow-lg transition-all duration-300 p-4 sm:p-6 ${className}`}
    >
      {children}
    </div>
  );
}
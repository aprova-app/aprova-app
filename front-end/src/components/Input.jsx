import { Search } from "lucide-react";

export default function Input({
  placeholder = "",
  icon = false,
  className = "",
  ...props
}) {
  return (
    <div
      className={`
        flex items-center gap-3
        bg-brand-bg
        border border-brand-border
        rounded-2xl
        px-4
        py-2.5
        transition-all
        duration-300
        focus-within:border-brand
        ${className}
      `}
    >
      {icon && (
        <Search size={20} className="shrink-0 text-brand-muted" />
      )}

      <input
        className="
          w-full min-w-0
          bg-transparent
          outline-none
          text-brand-text
          text-base
          leading-6
          placeholder:text-brand-muted
        "
        placeholder={placeholder}
        {...props}
      />
    </div>
  );
}
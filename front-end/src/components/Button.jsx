export default function Button({
  children,
  variant = "primary",
  className = "",
  ...props
}) {
  const variants = {
    primary:
      "bg-brand text-white hover:bg-brand-dark",

    secondary:
      "bg-brand-soft text-brand hover:bg-brand-placeholder",

    outline:
      "border border-brand-border bg-white text-brand hover:bg-brand-soft",
  };

  return (
    <button
      className={`
        px-6
        py-3
        rounded-2xl
        text-base
        leading-6
        font-semibold
        transition-all
        duration-300
        shadow-sm
        disabled:opacity-50
        disabled:cursor-not-allowed
        ${variants[variant]}
        ${className}
      `}
      {...props}
    >
      {children}
    </button>
  );
}
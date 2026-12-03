import { X } from "lucide-react";

export default function NotificationPanel({ notifications = [], id, onClose }) {
  return (
    <section
      id={id}
      aria-labelledby={`${id}-title`}
      className="absolute inset-x-0 top-full z-50 mt-3 max-h-[55dvh] overflow-y-auto md:left-auto md:right-0 md:w-[20rem] rounded-2xl border border-brand-border bg-white shadow-lg"
    >
      <div className="flex items-center justify-between border-b border-brand-border px-5 py-4">
        <h2 id={`${id}-title`} className="text-base font-bold text-brand-text">
          Notificações
        </h2>
        <button
          type="button"
          onClick={onClose}
          title="Fechar notificações"
          aria-label="Fechar notificações"
          className="flex h-8 w-8 items-center justify-center rounded-xl text-brand-muted transition hover:bg-brand-bg hover:text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
        >
          <X size={17} />
        </button>
      </div>

      {notifications.length ? (
        <ul className="max-h-80 divide-y divide-brand-border overflow-y-auto" aria-live="polite">
          {notifications.map((notification) => (
            <li key={notification.id} className="px-5 py-4">
              <p className="text-sm font-semibold text-brand-text">{notification.title}</p>
              <p className="mt-1 text-sm leading-5 text-brand-muted">{notification.message}</p>
            </li>
          ))}
        </ul>
      ) : (
        <p className="px-5 py-6 text-sm text-brand-muted" role="status" aria-live="polite">
          Você não tem notificações no momento.
        </p>
      )}
    </section>
  );
}
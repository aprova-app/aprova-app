export default function Footer() {
  return (
    <footer className="mt-10 flex flex-col gap-3 border-t border-brand-border pt-6 text-sm text-brand-muted sm:flex-row sm:items-center sm:justify-between">
      <p>&copy; {new Date().getFullYear()} AprovaApp. Dedicated to your success.</p>
      <nav className="flex flex-wrap gap-x-5 gap-y-2">
        <a href="#help" className="hover:text-brand transition-colors">Help Center</a>
        <a href="#privacy" className="hover:text-brand transition-colors">Privacy Policy</a>
        <a href="#terms" className="hover:text-brand transition-colors">Terms of Service</a>
        <a href="#support" className="hover:text-brand transition-colors">Support</a>
      </nav>
    </footer>
  );
}

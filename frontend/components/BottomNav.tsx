import Link from "next/link";

type Tab = "accueil" | "explorer" | "candidatures" | "profil";

const ICONS: Record<Tab, React.ReactNode> = {
  accueil: <path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z" />,
  explorer: (
    <>
      <circle cx="11" cy="11" r="7" />
      <path d="M20 20l-4-4" />
    </>
  ),
  candidatures: (
    <>
      <rect x="4" y="3" width="16" height="18" rx="2" />
      <path d="M8 8h8M8 12h8M8 16h5" />
    </>
  ),
  profil: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c1-4 4-6 8-6s7 2 8 6" />
    </>
  ),
};

const ITEMS: { tab: Tab; label: string; href: string | null }[] = [
  { tab: "accueil", label: "Accueil", href: "/" },
  { tab: "explorer", label: "Explorer", href: "/explorer" },
  { tab: "candidatures", label: "Candidatures", href: null },
  { tab: "profil", label: "Profil", href: null },
];

export default function BottomNav({ current }: { current: Tab }) {
  return (
    <nav className="bottom-nav" aria-label="Navigation principale">
      {ITEMS.map(({ tab, label, href }) => {
        const icon = (
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            {ICONS[tab]}
          </svg>
        );
        if (href === null) {
          return (
            <span key={tab} className="bottom-nav-item is-disabled" title="Bientôt disponible">
              {icon}
              {label}
            </span>
          );
        }
        return (
          <Link key={tab} href={href} className="bottom-nav-item" aria-current={current === tab ? "page" : undefined}>
            {icon}
            {label}
          </Link>
        );
      })}
    </nav>
  );
}

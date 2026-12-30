import Link from "next/link";

import BottomNav from "@/components/BottomNav";

const modules = [
  {
    title: "Bourses",
    text: "Excellence, critères sociaux, partielles, mobilité : toutes les bourses ouvertes à votre profil, de la licence au master.",
    badge: "Rentrée 2027",
    href: "/explorer",
  },
  {
    title: "Certifications",
    text: "Informatique, langages de programmation, autres filières et langues, gratuites ou payantes.",
    badge: "Gratuit ou payant",
    href: null,
  },
  {
    title: "Opportunités rémunérées",
    text: "Freelance, compétitions, programmes et stages rémunérés, classés par zone du monde.",
    badge: "Accessible depuis votre pays",
    href: null,
  },
];

export default function Home() {
  return (
    <>
    <main className="page">
      <section className="hero">
        <p className="eyebrow">Scholarship Radar</p>
        <h1>Ne ratez plus aucune bourse, certification ou opportunité.</h1>
        <p className="lead">
          Choisissez vos domaines d&apos;études : chaque offre reçoit un score de pertinence sur 100,
          expliqué critère par critère, et vous êtes alerté avant chaque date limite.
        </p>
        <form className="search" role="search" action="/explorer" method="get">
          <label htmlFor="q" className="sr-only">
            Rechercher
          </label>
          <input id="q" name="q" placeholder="Ex. master agronomie Europe" />
          <button type="submit">Rechercher</button>
        </form>
      </section>

      <section className="modules" aria-label="Modules">
        {modules.map((m) => (
          <article key={m.title} className="card">
            <span className="badge">{m.badge}</span>
            <h2>
              {m.href ? (
                <Link href={m.href} className="card-link">
                  {m.title}
                </Link>
              ) : (
                m.title
              )}
            </h2>
            <p>{m.text}</p>
            {!m.href && <p className="soon">Bientôt disponible</p>}
          </article>
        ))}
      </section>

      <footer className="footer">
        Projet open source en construction — voir la feuille de route dans le dépôt.
      </footer>
    </main>
    <BottomNav current="accueil" />
    </>
  );
}

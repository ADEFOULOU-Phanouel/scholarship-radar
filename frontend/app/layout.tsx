import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Scholarship Radar — Bourses, certifications et opportunités",
  description:
    "Trouvez les bourses, certifications et opportunités rémunérées adaptées à votre domaine, avec un score de pertinence.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}

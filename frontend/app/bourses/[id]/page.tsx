import type { Metadata } from "next";

import BottomNav from "@/components/BottomNav";
import FicheView from "./FicheView";

export const metadata: Metadata = {
  title: "Fiche bourse — Scholarship Radar",
  description: "Conditions, score de pertinence expliqué, calendrier et pièces demandées.",
};

export default async function FichePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <>
      <main className="app-screen">
        <FicheView id={id} />
      </main>
      <BottomNav current="explorer" />
    </>
  );
}

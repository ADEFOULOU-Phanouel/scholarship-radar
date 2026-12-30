import type { Metadata } from "next";
import { Suspense } from "react";

import BottomNav from "@/components/BottomNav";
import ExplorerView from "./ExplorerView";

export const metadata: Metadata = {
  title: "Explorer les bourses — Scholarship Radar",
  description: "Recherchez les bourses ouvertes à votre profil, triées par score de pertinence.",
};

export default function ExplorerPage() {
  return (
    <>
      <main className="app-screen">
        <Suspense fallback={<p className="results-bar">Chargement…</p>}>
          <ExplorerView />
        </Suspense>
      </main>
      <BottomNav current="explorer" />
    </>
  );
}

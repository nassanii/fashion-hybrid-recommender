import { CatalogSection } from "./CatalogSection";
import "./HomePage.css";
import { PicksSection } from "./PicksSection";

export function HomePage() {
  return (
    <main className="home page-column">
      <h1 className="visually-hidden">Selvedge store</h1>
      <PicksSection />
      <CatalogSection />
    </main>
  );
}

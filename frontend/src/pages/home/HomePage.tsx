import { fetchRecommendations } from "../../api/recommendations";
import { useAsync } from "../../hooks/useAsync";
import { CatalogSection } from "./CatalogSection";
import { HomeHero } from "./HomeHero";
import "./HomePage.css";
import { PicksSection } from "./PicksSection";

const PICKS_COUNT = 12;

export function HomePage() {
  // Fetched once here: the hero's rail and the picks shelf show the same picks
  const picks = useAsync((signal) => fetchRecommendations({ topK: PICKS_COUNT }, signal), []);

  return (
    <main>
      <HomeHero picks={picks.data?.results} />
      <div className="home page-column">
        <PicksSection picks={picks} />
        <CatalogSection />
      </div>
    </main>
  );
}

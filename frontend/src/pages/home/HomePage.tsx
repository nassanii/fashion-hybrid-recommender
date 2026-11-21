import { fetchRecommendations } from "../../api/recommendations";
import { useShopper } from "../../context/shopper";
import { useAsync } from "../../hooks/useAsync";
import { SESSION_ID } from "../../lib/session";
import { CatalogSection } from "./CatalogSection";
import { HomeHero } from "./HomeHero";
import "./HomePage.css";
import { PicksSection } from "./PicksSection";

const PICKS_COUNT = 12;

export function HomePage() {
  const { userId } = useShopper();

  // Fetched once here: the hero's rail and the picks shelf show the same picks.
  // [userId]: switching shopper in the header fetches that shopper's picks.
  const picks = useAsync((signal) => fetchRecommendations({ userId, sessionId: SESSION_ID, topK: PICKS_COUNT }, signal), [userId]);

  return (
    <main>
      <HomeHero picks={picks.data?.results} />
      <div className="home page-column">
        <PicksSection picks={picks} hasShopper={userId !== undefined} />
        <CatalogSection />
      </div>
    </main>
  );
}

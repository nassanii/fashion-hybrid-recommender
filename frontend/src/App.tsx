import { Route, Routes } from "react-router";

import { ScrollManager } from "./components/ScrollManager";
import { StoreHeader } from "./components/StoreHeader/StoreHeader";
import { HomePage } from "./pages/home/HomePage";
import { NotFoundPage } from "./pages/not-found/NotFoundPage";

/**
 * The header is outside <Routes>, so it stays on screen on every page.
 * <Routes> is the table "address → page": only the first matching route is drawn.
 */
export function App() {
  return (
    <>
      <ScrollManager />
      <StoreHeader />
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </>
  );
}

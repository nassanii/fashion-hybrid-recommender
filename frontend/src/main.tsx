// Global styles first, so component styles imported below can build on them and override them
import "./styles/tokens.css";
import "./styles/base.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";

import { App } from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* Reads and changes the address bar for the whole app (lesson 3) */}
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
);

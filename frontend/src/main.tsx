import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";

import { BrainProvider } from "@/context/BrainContext";
import App from "./App";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <BrainProvider>
        <App />
      </BrainProvider>
    </BrowserRouter>
  </StrictMode>
);

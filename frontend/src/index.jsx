import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import { LocaleProvider } from "./App.jsx";
import { AppRoutes } from "./routes.jsx";
import "./styles.css";

createRoot(document.getElementById("root")).render(
  <LocaleProvider>
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  </LocaleProvider>
);

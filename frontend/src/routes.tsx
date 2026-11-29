import type { RouteObject } from "react-router-dom";
import Shell from "./components/Shell";
import About from "./pages/About";
import Finding from "./pages/Finding";
import Findings from "./pages/Findings";
import Ledger from "./pages/Ledger";
import Methodology from "./pages/Methodology";
import NotFound from "./pages/NotFound";
import Withdrawn from "./components/Withdrawn";
import { acledContentEnabled } from "./lib/flags";

// Withdrawn 2026-11: the ledger and the findings rest on ACLED-classified weeks.
const gated = (page: JSX.Element) => (acledContentEnabled ? page : <Withdrawn />);

export const routes: RouteObject[] = [
  {
    element: <Shell />,
    children: [
      { path: "/", element: gated(<Ledger />) },
      { path: "/findings", element: gated(<Findings />) },
      { path: "/findings/:slug", element: gated(<Finding />) },
      { path: "/methodology", element: <Methodology /> },
      { path: "/about", element: <About /> },
      { path: "*", element: <NotFound /> },
    ],
  },
];

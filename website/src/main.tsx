import React from "react";
import ReactDOM from "react-dom/client";
import { HashRouter, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Home from "./pages/Home";
import CommodityLab from "./pages/CommodityLab";
import FizzFactory from "./pages/FizzFactory";
import { About, DataExplorer, Labs, MarketTerminal, NotFound, Research } from "./pages/Other";
import Evidence from "./pages/Evidence";
import Transparency from "./pages/Transparency";
import UncertaintyLab from "./pages/UncertaintyLab";
import IngredientIntelligence from "./pages/IngredientIntelligence";
import PriceTag from "./pages/PriceTag";
import "./styles.css";

// HashRouter: GitHub Pages serves static files only, so URLs look like /fizzonomics/#/data.
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <HashRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="commodity-lab" element={<CommodityLab />} />
          <Route path="market-terminal" element={<MarketTerminal />} />
          <Route path="fizz-factory" element={<FizzFactory />} />
          <Route path="research" element={<Research />} />
          <Route path="evidence" element={<Evidence />} />
          <Route path="transparency" element={<Transparency />} />
          <Route path="uncertainty-lab" element={<UncertaintyLab />} />
          <Route path="ingredients" element={<IngredientIntelligence />} />
          {/* Not in the main menu until its earnings data are loaded and its findings checked. */}
          <Route path="price-tag" element={<PriceTag />} />
          <Route path="data" element={<DataExplorer />} />
          <Route path="about" element={<About />} />
          <Route path="labs" element={<Labs />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </HashRouter>
  </React.StrictMode>,
);

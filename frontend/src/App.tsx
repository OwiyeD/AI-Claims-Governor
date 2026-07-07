import { BrowserRouter, Route, Routes } from "react-router-dom";
import NavBar from "./components/NavBar";
import { LastClaimProvider } from "./context/LastClaimContext";
import Home from "./pages/Home";
import SubmitClaim from "./pages/SubmitClaim";
import DecisionCard from "./pages/DecisionCard";
import HumanReview from "./pages/HumanReview";
import AuditTrail from "./pages/AuditTrail";
import GovernanceDashboard from "./pages/GovernanceDashboard";

export default function App() {
  return (
    <LastClaimProvider>
      <BrowserRouter>
        <div className="min-h-screen bg-neutral-50">
          <NavBar />
          <main className="mx-auto max-w-6xl px-4 py-6">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/submit" element={<SubmitClaim />} />
              <Route path="/claims/:claimId" element={<DecisionCard />} />
              <Route path="/claims/:claimId/review" element={<HumanReview />} />
              <Route path="/audit" element={<AuditTrail />} />
              <Route path="/dashboard" element={<GovernanceDashboard />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </LastClaimProvider>
  );
}

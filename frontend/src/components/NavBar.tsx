import { NavLink } from "react-router-dom";
import { useLastClaim } from "../context/LastClaimContext";

const LINKS = [
  { to: "/", label: "Home" },
  { to: "/submit", label: "Submit Claim" },
  { to: "/audit", label: "Audit Trail" },
  { to: "/dashboard", label: "Governance Dashboard" },
];

export default function NavBar() {
  const { lastClaimId } = useLastClaim();

  return (
    <nav className="border-b border-neutral-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-1 px-4 py-3">
        <span className="mr-4 text-lg font-semibold text-neutral-900">🛡️ ClaimGov AI</span>
        {LINKS.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            end={link.to === "/"}
            className={({ isActive }) =>
              `rounded-md px-3 py-1.5 text-sm font-medium ${
                isActive ? "bg-brand/10 text-brand" : "text-neutral-600 hover:bg-neutral-100"
              }`
            }
          >
            {link.label}
          </NavLink>
        ))}
        {lastClaimId && (
          <>
            <NavLink
              to={`/claims/${lastClaimId}`}
              className={({ isActive }) =>
                `rounded-md px-3 py-1.5 text-sm font-medium ${
                  isActive ? "bg-brand/10 text-brand" : "text-neutral-600 hover:bg-neutral-100"
                }`
              }
            >
              Decision Card
            </NavLink>
            <NavLink
              to={`/claims/${lastClaimId}/review`}
              className={({ isActive }) =>
                `rounded-md px-3 py-1.5 text-sm font-medium ${
                  isActive ? "bg-brand/10 text-brand" : "text-neutral-600 hover:bg-neutral-100"
                }`
              }
            >
              Human Review
            </NavLink>
            <span className="ml-2 text-xs text-neutral-400">last: {lastClaimId}</span>
          </>
        )}
      </div>
    </nav>
  );
}

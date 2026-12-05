import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  BarChart3,
  Handshake,
  LayoutDashboard,
  Leaf,
  Menu,
  Package,
  ShieldCheck,
  Tag,
  X,
} from "lucide-react";
import { HealthBadge, type HealthState } from "./HealthBadge";

interface LayoutProps {
  health: HealthState;
  onRefreshHealth: () => void;
}

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/inventory", label: "Inventory", icon: Package, end: false },
  { to: "/pricing", label: "Pricing", icon: Tag, end: false },
  { to: "/negotiations", label: "Negotiations", icon: Handshake, end: false },
  { to: "/analytics", label: "Analytics", icon: BarChart3, end: false },
] as const;

export function Layout({ health, onRefreshHealth }: LayoutProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navContent = (
    <div className="flex h-full flex-col justify-between">
      <div>
        <div className="flex items-center gap-3 px-4 py-5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-600 text-white shadow-sm">
            <Leaf className="h-5 w-5" />
          </div>
          <div>
            <p className="text-base font-bold tracking-tight text-slate-900">BargainIQ</p>
            <p className="text-xs font-medium text-emerald-700">Retail Sustainability</p>
          </div>
        </div>

        <nav aria-label="Primary navigation" className="mt-3 space-y-1 px-3">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? "bg-emerald-600 text-white shadow-sm"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="m-3 rounded-xl border border-emerald-200/80 bg-emerald-50/70 p-3.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-emerald-900">
          <ShieldCheck className="h-4 w-4 text-emerald-700" />
          <span>Safety Guardrail</span>
        </div>
        <p className="mt-1.5 text-xs leading-relaxed text-emerald-800">
          Expired inventory is never recommended for markdown or bulk negotiation.
        </p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 lg:flex">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white lg:block">
        {navContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={() => setMobileMenuOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-50 w-64 bg-white shadow-xl">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(false)}
              aria-label="Close navigation menu"
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
            >
              <X className="h-5 w-5" />
            </button>
            {navContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
          <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-4 sm:px-6 lg:flex-row lg:items-center lg:justify-between lg:px-8">
            <div className="flex items-start gap-3">
              <button
                type="button"
                onClick={() => setMobileMenuOpen(true)}
                aria-label="Open navigation menu"
                className="mt-0.5 rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <h1 className="text-xl font-bold tracking-tight text-slate-900 sm:text-2xl">
                  BargainIQ
                </h1>
                <p className="mt-0.5 text-sm text-slate-600">
                  AI-assisted dynamic pricing and safe bulk negotiation for near-expiry inventory.
                </p>
              </div>
            </div>

            <div className="flex items-center">
              <HealthBadge health={health} onRefresh={onRefreshHealth} />
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

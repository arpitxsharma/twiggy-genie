import React from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import {
  Sparkles,
  MessageSquare,
  UtensilsCrossed,
  PackageCheck,
  User,
  Activity,
  LogOut,
  MapPin,
} from 'lucide-react'
import { useAuth } from '../lib/auth'
import { formatAllergenLabel, formatDietLabel } from '../lib/friendly'

export function Navbar() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const navItems = [
    { to: '/app', label: 'Genie', icon: MessageSquare },
    { to: '/explore', label: 'Browse', icon: UtensilsCrossed },
    { to: '/orders', label: 'Orders', icon: PackageCheck },
    { to: '/profile', label: 'Profile', icon: User },
    { to: '/evals', label: 'Eval', icon: Activity },
  ]

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-ink-200/70 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6">
          <Link to={user ? '/app' : '/'} className="flex shrink-0 items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
              <Sparkles className="h-5 w-5" />
            </div>
            <div className="leading-tight">
              <div className="font-display text-base font-extrabold tracking-tight text-ink-950">
                Twiggy <span className="text-brand-600">Genie</span>
              </div>
              <div className="hidden text-[10px] font-medium text-ink-500 sm:block">
                Smart Food Delivery
              </div>
            </div>
          </Link>

          {user ? (
            <>
              <nav className="hidden items-center gap-1 md:flex" aria-label="Primary navigation">
                {navItems.map(({ to, label, icon: Icon }) => {
                  const active = location.pathname === to
                  const isEval = to === '/evals'
                  return (
                    <Link
                      key={to}
                      to={to}
                      aria-current={active ? 'page' : undefined}
                      className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                        active
                          ? 'bg-brand-50 text-brand-700'
                          : isEval
                          ? 'text-ink-500 hover:bg-ink-100 hover:text-ink-800'
                          : 'text-ink-700 hover:bg-ink-100 hover:text-ink-950'
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                      {label}
                    </Link>
                  )
                })}
              </nav>

              <div className="flex items-center gap-2">
                <Link
                  to="/profile"
                  className="hidden items-center gap-1.5 rounded-full border border-ink-200 bg-warm-50 px-3 py-1.5 text-xs font-semibold text-ink-700 transition hover:border-brand-200 hover:bg-brand-50/40 lg:flex"
                  title="Edit your location and food preferences"
                >
                  <MapPin className="h-3.5 w-3.5 text-brand-600" />
                  <span>{user.city}</span>
                  <span className="text-ink-300">·</span>
                  <span className="text-verified-700">{formatDietLabel(user.diet)}</span>
                  {user.allergens.length > 0 && (
                    <span className="text-ink-500">
                      · No {user.allergens.map(formatAllergenLabel).join(', ')}
                    </span>
                  )}
                </Link>

                <button
                  onClick={handleLogout}
                  className="btn-ghost px-2.5 py-2 text-xs text-ink-600 sm:text-sm"
                  aria-label="Sign out"
                >
                  <LogOut className="h-4 w-4" />
                  <span className="hidden sm:inline">Sign out</span>
                </button>
              </div>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Link to="/auth?mode=login" className="btn-ghost text-sm">
                Log in
              </Link>
              <Link to="/auth?mode=signup" className="btn-primary py-2 text-sm">
                Order now
              </Link>
            </div>
          )}
        </div>
      </header>

      {/* Mobile fixed bottom navigation bar — app-like Swiggy/Zomato ergonomics */}
      {user && (
        <nav
          aria-label="Mobile navigation"
          className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 border-t border-ink-200 bg-white/95 px-1 pb-[env(safe-area-inset-bottom)] pt-1.5 backdrop-blur md:hidden"
        >
          {navItems.map(({ to, label, icon: Icon }) => {
            const active = location.pathname === to
            return (
              <Link
                key={to}
                to={to}
                aria-current={active ? 'page' : undefined}
                className={`flex flex-col items-center justify-center gap-0.5 rounded-lg py-1 text-[10px] font-semibold transition ${
                  active ? 'text-brand-600' : 'text-ink-500'
                }`}
              >
                <Icon className={`h-5 w-5 ${active ? 'stroke-[2.4]' : ''}`} />
                <span>{label}</span>
              </Link>
            )
          })}
        </nav>
      )}
    </>
  )
}

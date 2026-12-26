import React from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { ShieldCheck, MessageSquare, PackageCheck, User, Activity, LogOut, Sparkles, UtensilsCrossed } from 'lucide-react'
import { useAuth } from '../lib/auth'

export function Navbar() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const navItems = [
    { to: '/app', label: 'Genie Chat', icon: MessageSquare },
    { to: '/explore', label: 'Browse', icon: UtensilsCrossed },
    { to: '/orders', label: 'Orders', icon: PackageCheck },
    { to: '/evals', label: 'Eval & Safety', icon: Activity },
    { to: '/profile', label: 'Profile', icon: User },
  ]

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  return (
    <header className="sticky top-0 z-40 border-b border-ink-200/70 bg-white/90 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <Link to={user ? '/app' : '/'} className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink-950 text-brand-400 shadow-sm">
            <Sparkles className="h-5 w-5" />
          </div>
          <div className="leading-tight">
            <div className="flex items-center gap-1.5 font-display text-base font-extrabold tracking-tight text-ink-950">
              Twiggy <span className="text-brand-600">Genie</span>
            </div>
            <div className="hidden text-[10px] font-medium uppercase tracking-wider text-ink-500 sm:block">
              Verified MCP Food Agent
            </div>
          </div>
        </Link>

        {user ? (
          <>
            <nav className="hidden items-center gap-1 md:flex" aria-label="Primary navigation">
              {navItems.map(({ to, label, icon: Icon }) => {
                const active = location.pathname === to
                return (
                  <Link
                    key={to}
                    to={to}
                    aria-current={active ? 'page' : undefined}
                    className={`flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                      active
                        ? 'bg-brand-50 text-brand-700'
                        : 'text-ink-600 hover:bg-ink-100 hover:text-ink-900'
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                    {label}
                  </Link>
                )
              })}
            </nav>

            <div className="flex items-center gap-2.5">
              <div className="hidden items-center gap-1.5 rounded-full border border-verified-100 bg-verified-50 px-2.5 py-1 text-xs font-semibold text-verified-700 lg:flex">
                <ShieldCheck className="h-3.5 w-3.5" />
                <span className="capitalize">{user.diet}</span>
                {user.allergens.length > 0 && (
                  <span className="text-verified-600">· no {user.allergens.join(', ')}</span>
                )}
              </div>
              <button onClick={handleLogout} className="btn-ghost text-ink-600" title="Log out">
                <LogOut className="h-4 w-4" />
                <span className="hidden sm:inline">Sign out</span>
              </button>
            </div>
          </>
        ) : (
          <div className="flex items-center gap-2">
            <Link to="/auth?mode=login" className="btn-ghost">
              Log in
            </Link>
            <Link to="/auth?mode=signup" className="btn-primary py-2">
              Get started
            </Link>
          </div>
        )}
      </div>

      {user && (
        <nav
          className="flex items-center justify-around border-t border-ink-200/70 bg-white px-2 py-1.5 md:hidden"
          aria-label="Mobile navigation"
        >
          {navItems.map(({ to, label, icon: Icon }) => {
            const active = location.pathname === to
            return (
              <Link
                key={to}
                to={to}
                className={`flex flex-col items-center gap-0.5 rounded-lg px-2.5 py-1 text-[10px] font-semibold ${
                  active ? 'text-brand-600' : 'text-ink-500'
                }`}
              >
                <Icon className="h-4 w-4" />
                {label.split(' ')[0]}
              </Link>
            )
          })}
        </nav>
      )}
    </header>
  )
}

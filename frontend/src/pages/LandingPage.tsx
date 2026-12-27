import React from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Clock,
  HeartHandshake,
  MapPin,
  Search,
  ShieldCheck,
  Sparkles,
  Star,
  Truck,
} from 'lucide-react'
import { useAuth } from '../lib/auth'
import { FoodImage } from '../components/FoodImage'

const HERO_DISHES = [
  {
    name: 'Mysore Masala Dosa',
    restaurant: 'South Indian · 22 min',
    rating: '4.6',
    price: '₹220',
    cuisine: 'South Indian',
    img: 'https://images.unsplash.com/photo-1668236543090-82eba5ee5976?auto=format&fit=crop&w=800&q=80',
  },
  {
    name: 'Hyderabadi Veg Biryani',
    restaurant: 'Biryani · 28 min',
    rating: '4.5',
    price: '₹295',
    cuisine: 'Biryani',
    img: 'https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80',
  },
  {
    name: 'Kadai Paneer Bowl',
    restaurant: 'North Indian · 25 min',
    rating: '4.4',
    price: '₹260',
    cuisine: 'North Indian',
    img: 'https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&w=800&q=80',
  },
  {
    name: 'Fresh Quinoa Salad',
    restaurant: 'Healthy · 19 min',
    rating: '4.7',
    price: '₹240',
    cuisine: 'Healthy',
    img: 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=800&q=80',
  },
]

const TRY_PROMPTS = [
  'Something spicy under ₹300 in 30 minutes',
  'Light Jain lunch with mild spice',
  'No peanuts, vegetarian dinner nearby',
  'Kuch teekha veg 300 ke andar',
]

const FEATURES = [
  {
    icon: MapPin,
    title: 'Discover nearby restaurants',
    desc: 'Browse open kitchens across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, and Pune with honest delivery times.',
  },
  {
    icon: Sparkles,
    title: 'Personalised AI food recommendations',
    desc: 'Just type what you feel like eating — spicy, light, quick, or budget-friendly — and Genie finds your best matches.',
  },
  {
    icon: HeartHandshake,
    title: 'Dietary & allergen preferences',
    desc: 'Save Veg, Jain, Eggetarian, or allergy preferences once. We filter your menu automatically and flag missing allergen details.',
  },
  {
    icon: ShieldCheck,
    title: 'Simple ordering & safe checkout',
    desc: 'Review your full bill, items, and delivery estimate before anything is placed. Extra confirmation for orders over ₹2,000.',
  },
  {
    icon: Truck,
    title: 'Live order tracking',
    desc: 'Follow every step from kitchen acceptance to doorstep delivery, and cancel easily before cooking starts.',
  },
]

export function LandingPage() {
  const { user } = useAuth()

  return (
    <div className="min-h-[calc(100vh-4rem)]">
      {/* Hero */}
      <section className="mx-auto max-w-7xl px-4 pb-14 pt-10 sm:px-6 sm:pb-20 sm:pt-16">
        <div className="grid items-center gap-10 lg:grid-cols-12">
          <div className="lg:col-span-6">
            <div className="inline-flex items-center gap-2 rounded-full bg-brand-100/80 px-3.5 py-1.5 text-xs font-bold text-brand-700">
              <Sparkles className="h-3.5 w-3.5" />
              Your personal AI food assistant
            </div>

            <h1 className="mt-5 font-display text-4xl font-extrabold leading-[1.08] tracking-tight text-ink-950 sm:text-5xl lg:text-[3.5rem]">
              Craving something good?
              <br />
              Just <span className="text-brand-600">ask Genie.</span>
            </h1>

            <p className="mt-4 max-w-xl text-base leading-relaxed text-ink-600 sm:text-lg">
              Tell us your mood, budget, and dietary needs in plain English or Hinglish. Twiggy
              Genie finds great local dishes, checks your preferences, and gets you from craving to
              checkout in seconds.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Link
                to={user ? '/app' : '/auth?mode=signup'}
                className="btn-primary rounded-2xl px-6 py-3.5 text-base shadow-md shadow-brand-600/20"
              >
                {user ? 'Order with Genie' : 'Start ordering'}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to={user ? '/explore' : '/auth?mode=login'}
                className="btn-secondary rounded-2xl px-5 py-3.5 text-base"
              >
                <Search className="h-4 w-4 text-ink-500" />
                Browse restaurants
              </Link>
            </div>

            <div className="mt-7 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs font-semibold text-ink-600">
              <span className="inline-flex items-center gap-1.5">
                <Clock className="h-4 w-4 text-brand-600" />
                Fast local delivery
              </span>
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4 text-verified-600" />
                Diet &amp; allergy aware
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Star className="h-4 w-4 fill-amber-400 text-amber-400" />
                120+ restaurants across 6 cities
              </span>
            </div>
          </div>

          {/* Appetizing Food Bento Showcase */}
          <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:col-span-6">
            {HERO_DISHES.map((dish, idx) => (
              <div
                key={dish.name}
                className={`card overflow-hidden transition hover:-translate-y-0.5 hover:shadow-elevated ${
                  idx === 1 || idx === 3 ? 'sm:translate-y-5' : ''
                }`}
              >
                <div className="relative aspect-[4/3] w-full overflow-hidden">
                  <FoodImage
                    src={dish.img}
                    alt={dish.name}
                    cuisine={dish.cuisine}
                    priority={idx < 2}
                    className="h-full w-full"
                  />
                  <div className="absolute right-2 top-2 inline-flex items-center gap-1 rounded-lg bg-white/95 px-2 py-0.5 text-[11px] font-bold text-ink-900 shadow-sm">
                    <Star className="h-3 w-3 fill-emerald-600 text-emerald-600" />
                    {dish.rating}
                  </div>
                </div>
                <div className="p-3">
                  <div className="truncate text-sm font-bold text-ink-950">{dish.name}</div>
                  <div className="mt-0.5 flex items-center justify-between text-xs text-ink-500">
                    <span className="truncate">{dish.restaurant}</span>
                    <span className="shrink-0 font-bold text-ink-900">{dish.price}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Try asking Genie */}
      <section className="border-y border-ink-200/70 bg-white py-12">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="flex flex-wrap items-end justify-between gap-2">
            <div>
              <h2 className="font-display text-xl font-extrabold text-ink-950 sm:text-2xl">
                Order just by chatting
              </h2>
              <p className="mt-1 text-sm text-ink-500">
                Try one of these to see Genie find great meals tailored to your taste.
              </p>
            </div>
          </div>

          <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {TRY_PROMPTS.map((p) => (
              <Link
                key={p}
                to={user ? `/app?q=${encodeURIComponent(p)}` : '/auth?mode=signup'}
                className="group flex flex-col justify-between rounded-2xl border border-ink-200 bg-warm-50 p-4 text-sm font-semibold text-ink-800 transition hover:border-brand-300 hover:bg-brand-50/50"
              >
                <span>“{p}”</span>
                <span className="mt-3 inline-flex items-center gap-1 text-xs font-bold text-brand-600">
                  Ask Genie <ArrowRight className="h-3.5 w-3.5 transition group-hover:translate-x-0.5" />
                </span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Customer Features */}
      <section className="mx-auto max-w-7xl px-4 py-14 sm:px-6 sm:py-20">
        <div className="max-w-2xl">
          <h2 className="font-display text-3xl font-extrabold tracking-tight text-ink-950">
            Everything you expect from a great food app — made smarter
          </h2>
          <p className="mt-2 text-ink-600">
            Simple enough for anyone to use. Careful enough for every diet and allergy.
          </p>
        </div>

        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card p-6 transition hover:border-brand-200">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 font-display text-lg font-bold text-ink-950">{title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-ink-600">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Clean footer with discreet judge hub link */}
      <footer className="border-t border-ink-200/70 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-6 text-xs text-ink-500 sm:px-6">
          <div className="flex items-center gap-2 font-semibold text-ink-700">
            <Sparkles className="h-3.5 w-3.5 text-brand-600" />
            Twiggy Genie — Smart food delivery, made personal.
          </div>
          <div className="flex items-center gap-4">
            <Link to={user ? '/explore' : '/auth?mode=login'} className="hover:text-ink-900">
              Browse Restaurants
            </Link>
            <Link to={user ? '/orders' : '/auth?mode=login'} className="hover:text-ink-900">
              Track Order
            </Link>
            <Link to="/evals" className="hover:text-ink-900">
              Safety &amp; Transparency
            </Link>
          </div>
        </div>
      </footer>
    </div>
  )
}

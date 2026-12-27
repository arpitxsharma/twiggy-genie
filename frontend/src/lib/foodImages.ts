/**
 * Curated appetizing food photography mapped by dish keywords and cuisines.
 * Purely presentational imagery — never used as ingredient or allergen evidence.
 */

const DISH_IMAGE_MAP: Array<[RegExp, string]> = [
  [/biryani/i, 'https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80'],
  [/dosa|masala dosa|mysore/i, 'https://images.unsplash.com/photo-1668236543090-82eba5ee5976?auto=format&fit=crop&w=800&q=80'],
  [/vada pav/i, 'https://images.unsplash.com/photo-1606491956689-2ea866880c84?auto=format&fit=crop&w=800&q=80'],
  [/pani puri|bhel puri|dabeli|chaat/i, 'https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=800&q=80'],
  [/pav bhaji/i, 'https://images.unsplash.com/photo-1606491956689-2ea866880c84?auto=format&fit=crop&w=800&q=80'],
  [/medu vada|idli|upma/i, 'https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=800&q=80'],
  [/paneer|butter masala|kadai/i, 'https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&w=800&q=80'],
  [/butter chicken|chettinad|rogan josh|chicken/i, 'https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&w=800&q=80'],
  [/mutton/i, 'https://images.unsplash.com/photo-1545247181-516773cae754?auto=format&fit=crop&w=800&q=80'],
  [/prawn|crab|fish|seafood/i, 'https://images.unsplash.com/photo-1559737558-2f5a35f4523b?auto=format&fit=crop&w=800&q=80'],
  [/noodles|hakka/i, 'https://images.unsplash.com/photo-1585032226651-759b368d7246?auto=format&fit=crop&w=800&q=80'],
  [/fried rice|schezwan/i, 'https://images.unsplash.com/photo-1603133872878-684f208fb84b?auto=format&fit=crop&w=800&q=80'],
  [/manchurian|chilli/i, 'https://images.unsplash.com/photo-1525755662778-989d0524087e?auto=format&fit=crop&w=800&q=80'],
  [/paratha|chole|bhature|dal/i, 'https://images.unsplash.com/photo-1546833999-b9f581a1996d?auto=format&fit=crop&w=800&q=80'],
  [/brownie|chocolate/i, 'https://images.unsplash.com/photo-1606313564200-e75d5e30476c?auto=format&fit=crop&w=800&q=80'],
  [/rasmalai|gulab|custard|chikki|dessert/i, 'https://images.unsplash.com/photo-1551024601-bec78aea704b?auto=format&fit=crop&w=800&q=80'],
  [/salad|quinoa|sprouts|khichdi|healthy/i, 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=800&q=80'],
  [/rice|thali/i, 'https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80'],
]

const CUISINE_IMAGE_MAP: Record<string, string> = {
  'south indian': 'https://images.unsplash.com/photo-1668236543090-82eba5ee5976?auto=format&fit=crop&w=800&q=80',
  'north indian': 'https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80',
  chinese: 'https://images.unsplash.com/photo-1585032226651-759b368d7246?auto=format&fit=crop&w=800&q=80',
  biryani: 'https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80',
  healthy: 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=800&q=80',
  'street food': 'https://images.unsplash.com/photo-1606491956689-2ea866880c84?auto=format&fit=crop&w=800&q=80',
  seafood: 'https://images.unsplash.com/photo-1559737558-2f5a35f4523b?auto=format&fit=crop&w=800&q=80',
  desserts: 'https://images.unsplash.com/photo-1551024601-bec78aea704b?auto=format&fit=crop&w=800&q=80',
}

const DEFAULT_FOOD_IMG =
  'https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80'

export function getDishImage(name: string, cuisine?: string): string {
  for (const [pattern, url] of DISH_IMAGE_MAP) {
    if (pattern.test(name)) return url
  }
  if (cuisine) {
    const key = cuisine.trim().toLowerCase()
    if (CUISINE_IMAGE_MAP[key]) return CUISINE_IMAGE_MAP[key]
  }
  return DEFAULT_FOOD_IMG
}

export function getCuisineImage(cuisine: string): string {
  const key = (cuisine || '').trim().toLowerCase()
  return CUISINE_IMAGE_MAP[key] || DEFAULT_FOOD_IMG
}

export function getCuisineGradient(cuisine?: string): string {
  const key = (cuisine || '').trim().toLowerCase()
  if (key.includes('south')) return 'from-amber-100 to-orange-100 text-orange-700'
  if (key.includes('chinese')) return 'from-rose-100 to-orange-100 text-rose-700'
  if (key.includes('healthy')) return 'from-emerald-100 to-teal-100 text-emerald-700'
  if (key.includes('dessert')) return 'from-pink-100 to-amber-100 text-pink-700'
  if (key.includes('seafood')) return 'from-sky-100 to-cyan-100 text-sky-700'
  if (key.includes('biryani')) return 'from-orange-100 to-amber-200 text-orange-800'
  return 'from-orange-50 to-amber-100 text-brand-700'
}

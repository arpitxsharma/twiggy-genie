import type { Order } from '../types'

/**
 * Customer-friendly formatting helpers.
 * Keeps ordinary ordering UI natural while preserving full technical data in Developer/Judge views.
 */

export const FRIENDLY_LOADING_STEPS = [
  'Finding restaurants',
  'Checking your preferences',
  'Checking delivery time',
]

export const ORDER_STATUS_META: Record<
  Order['status'],
  { label: string; headline: string; badgeClass: string }
> = {
  PLACED: {
    label: 'Order placed',
    headline: 'We’ve sent your order to the restaurant',
    badgeClass: 'bg-brand-50 text-brand-700 border-brand-200',
  },
  ACCEPTED: {
    label: 'Accepted',
    headline: 'The restaurant has accepted your order',
    badgeClass: 'bg-sky-50 text-sky-700 border-sky-200',
  },
  PREPARING: {
    label: 'Preparing',
    headline: 'Your food is being freshly prepared',
    badgeClass: 'bg-amber-50 text-amber-800 border-amber-200',
  },
  OUT_FOR_DELIVERY: {
    label: 'On the way',
    headline: 'Your delivery partner is heading to you',
    badgeClass: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  },
  DELIVERED: {
    label: 'Delivered',
    headline: 'Enjoy your meal!',
    badgeClass: 'bg-verified-50 text-verified-700 border-verified-100',
  },
  CANCELLED: {
    label: 'Cancelled',
    headline: 'This order was cancelled',
    badgeClass: 'bg-rose-50 text-rose-700 border-rose-200',
  },
}

export function formatAllergenLabel(a: string): string {
  return a.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
}

export function formatDietLabel(diet: string): string {
  switch (diet) {
    case 'jain':
      return 'Jain'
    case 'veg':
      return 'Vegetarian'
    case 'eggetarian':
      return 'Eggetarian'
    case 'nonveg':
      return 'Non-Veg'
    default:
      return diet
  }
}

/**
 * Remove internal developer tokens/notices from the customer-facing chat bubble text
 * (while keeping them untouched in the collapsible Developer/Judge panel).
 */
export function cleanCustomerReply(raw: string): string {
  if (!raw) return ''
  const lines = raw
    .split('\n')
    .filter((line) => {
      const l = line.toLowerCase()
      if (l.includes('security notice:') && l.includes('untrusted instructions')) return false
      if (l.includes('prompt-injection')) return false
      return true
    })
    .map((line) =>
      line
        // Remove inline bracketed dish IDs like [`D0001`] or (`R007`)
        .replace(/\s*\[\s*`?D\d{4}`?\s*\]/gi, '')
        .replace(/\s*\(\s*`?R\d{3}`?,?\s*/gi, ' (')
        // Replace technical phrasing with warm customer phrasing
        .replace(/\(allergen info incomplete\)/gi, '(allergen details unavailable)')
        .replace(/confirm_high_value=true/gi, 'extra confirmation')
        .replace(/Confirmation ID:\s*`[^`]+`/gi, 'Ready for your confirmation below')
        .replace(/\bdiet:\s*`([^`]+)`/gi, '$1')
        .replace(/allergens excluded:\s*`([^`]+)`/gi, 'avoiding: $1')
        .replace(/allergens:\s*`([^`]+)`/gi, 'avoiding: $1')
        .replace(/Click \*\*Confirm & Place Order\*\* in the preview card to authorize this exact transaction\./gi, 'Tap **Review & Checkout** when you’re ready to confirm.')
    )

  return lines.join('\n').replace(/\n{3,}/g, '\n\n').trim()
}

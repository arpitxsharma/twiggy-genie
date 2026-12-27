import React, { useState } from 'react'
import { UtensilsCrossed } from 'lucide-react'
import { getCuisineGradient } from '../lib/foodImages'

interface Props {
  src: string
  alt: string
  cuisine?: string
  className?: string
  priority?: boolean
}

export function FoodImage({ src, alt, cuisine, className = '', priority = false }: Props) {
  const [failed, setFailed] = useState(false)

  if (failed || !src) {
    return (
      <div
        className={`flex items-center justify-center bg-gradient-to-br ${getCuisineGradient(cuisine)} ${className}`}
        aria-label={alt}
      >
        <UtensilsCrossed className="h-8 w-8 opacity-60" />
      </div>
    )
  }

  return (
    <img
      src={src}
      alt={alt}
      loading={priority ? 'eager' : 'lazy'}
      decoding="async"
      onError={() => setFailed(true)}
      className={`object-cover ${className}`}
    />
  )
}

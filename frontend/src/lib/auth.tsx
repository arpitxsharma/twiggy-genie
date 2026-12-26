import React, { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { api, getStoredToken, setStoredToken } from './api'
import type { UserProfile } from '../types'

interface AuthContextValue {
  user: UserProfile | null
  token: string | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  signup: (payload: {
    email: string
    password: string
    name: string
    diet: string
    allergens: string[]
    city: string
    address: string
    budget: number
    spice_preference: number
  }) => Promise<void>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
  setUserDirect: (u: UserProfile) => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null)
  const [token, setToken] = useState<string | null>(() => getStoredToken())
  const [loading, setLoading] = useState<boolean>(!!getStoredToken())

  const refreshUser = useCallback(async () => {
    const t = getStoredToken()
    if (!t) {
      setUser(null)
      setToken(null)
      setLoading(false)
      return
    }
    try {
      const profile = await api.me()
      setUser(profile)
      setToken(t)
    } catch {
      setStoredToken(null)
      setUser(null)
      setToken(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  const login = async (email: string, password: string) => {
    const res = await api.login({ email, password })
    setStoredToken(res.token)
    setToken(res.token)
    setUser(res.user)
  }

  const signup = async (payload: {
    email: string
    password: string
    name: string
    diet: string
    allergens: string[]
    city: string
    address: string
    budget: number
    spice_preference: number
  }) => {
    const res = await api.signup(payload)
    setStoredToken(res.token)
    setToken(res.token)
    setUser(res.user)
  }

  const logout = async () => {
    try {
      await api.logout()
    } catch {
      // ignore logout error
    }
    setStoredToken(null)
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider
      value={{ user, token, loading, login, signup, logout, refreshUser, setUserDirect: setUser }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}

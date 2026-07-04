"use client";

import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import { api, type TokenResponse } from "./api";

interface User {
  email: string;
  role: string;
  id: string;
}

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

function parseJwt(token: string): Record<string, unknown> | null {
  try {
    const base64Url = token.split(".")[1];
    const base64 = base64Url.replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(atob(base64));
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const setUserFromToken = useCallback((token: string) => {
    const payload = parseJwt(token);
    if (payload) {
      setUser({
        id: payload.sub as string,
        email: (payload.email as string) || "",
        role: (payload.role as string) || "USER",
      });
    }
  }, []);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (token) {
      setUserFromToken(token);
    }
    setIsLoading(false);
  }, [setUserFromToken]);

  const login = async (email: string, password: string) => {
    const data = await api.post<TokenResponse>("/auth/login", { email, password });
    localStorage.setItem("access_token", data.access_token);
    setUserFromToken(data.access_token);
  };

  const register = async (email: string, password: string) => {
    const data = await api.post<TokenResponse>("/auth/register", { email, password });
    localStorage.setItem("access_token", data.access_token);
    setUserFromToken(data.access_token);
  };

  const logout = () => {
    localStorage.removeItem("access_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: !!user,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}

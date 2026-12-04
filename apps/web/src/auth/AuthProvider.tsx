// Who is signed in. Registered in the providers glue; every token change is handed to the API client.
import React, { createContext, useContext, useEffect, useState } from 'react';
import { setAuthToken } from '../api/client';
import { signIn, signOut, subscribeToSession } from './firebaseClient';

export type AuthState = { status: 'loading' } | { status: 'signed-out' } | { status: 'signed-in'; email: string | null };

export type Auth = AuthState & { signIn: typeof signIn; signOut: typeof signOut };

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children?: React.ReactNode }) {
  const [state, setState] = useState<AuthState>({ status: 'loading' });
  useEffect(() => subscribeToSession((session) => {
    setAuthToken(session?.token ?? null);                                    // before the pages that call the API appear
    setState(session ? { status: 'signed-in', email: session.email } : { status: 'signed-out' });
  }), []);
  return <AuthContext.Provider value={{ ...state, signIn, signOut }}>{children}</AuthContext.Provider>;
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error('useAuth needs the AuthProvider');
  return auth;
}

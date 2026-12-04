// Firebase Authentication. The SDK is loaded and initialised on first use, never at import, so the app shell renders
// without configuration.
import { firebaseConfig } from './firebaseConfig';

export interface Session { email: string | null; token: string }

export const isConfigured = (): boolean => Object.values(firebaseConfig).every(Boolean);

async function load() {
  const [{ initializeApp }, sdk] = await Promise.all([import('firebase/app'), import('firebase/auth')]);
  return { sdk, auth: sdk.getAuth(initializeApp(firebaseConfig)) };
}

let loaded: ReturnType<typeof load> | null = null;
function firebase() {
  if (!isConfigured()) return Promise.reject(new Error('Firebase is not configured'));
  return (loaded ??= load());
}

export async function signIn(email: string, password: string): Promise<void> {
  const { sdk, auth } = await firebase();
  await sdk.signInWithEmailAndPassword(auth, email, password);
}

export async function signOut(): Promise<void> {
  const { sdk, auth } = await firebase();
  await sdk.signOut(auth);
}

/** The signed-in user's ID token, renewed by Firebase when it is about to expire; null when signed out. */
export async function currentToken(): Promise<string | null> {
  const { auth } = await firebase();
  return auth.currentUser ? auth.currentUser.getIdToken() : null;
}

/** Calls `listener` now and on every sign-in, sign-out and token change. Returns the function that stops it. */
export function subscribeToSession(listener: (session: Session | null) => void): () => void {
  if (!isConfigured()) {
    listener(null);
    return () => undefined;
  }
  let stopped = false;
  let stop: (() => void) | undefined;
  const signedOut = () => { if (!stopped) listener(null); };
  firebase().then(({ sdk, auth }) => {
    if (stopped) return;
    stop = sdk.onIdTokenChanged(auth, (user) => {
      if (!user) return signedOut();
      user.getIdToken().then((token) => { if (!stopped) listener({ email: user.email, token }); }, signedOut);
    });
  }).catch(signedOut);
  return () => { stopped = true; stop?.(); };
}

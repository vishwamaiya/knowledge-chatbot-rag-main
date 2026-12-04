// The only module that reads the VITE_FIREBASE_* variables. Jest cannot parse import.meta, so it maps this file to
// src/testing/firebaseConfig.stub.ts.
export const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY ?? '',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN ?? '',
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID ?? '',
  appId: import.meta.env.VITE_FIREBASE_APP_ID ?? ''
};

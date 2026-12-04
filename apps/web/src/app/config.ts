// Scaffold-owned glue file (STORY-105). Modules register at the markers below; do not edit the marked lines by hand.
// knm:imports

export const config = [
  // knm:entries
  { key: 'PORT', default: "5173" }, // knm:module react-vite
  { key: 'API_PROXY_TARGET', default: "" }, // knm:module openapi-client
  { key: 'VITE_FIREBASE_API_KEY', default: "" },
  { key: 'VITE_FIREBASE_AUTH_DOMAIN', default: "" },
  { key: 'VITE_FIREBASE_PROJECT_ID', default: "" },
  { key: 'VITE_FIREBASE_APP_ID', default: "" },
  // knm:entries-end
];

// Scaffold-owned glue file (STORY-105). Modules register at the markers below; do not edit the marked lines by hand.
// knm:imports
import { RequireAuth, SIGN_IN_PATH } from '../auth/RequireAuth';
import { AFTER_SIGN_IN_PATH, SignInPage } from '../auth/SignInPage';
import { CreateDeploymentPage } from '../deployments/CreateDeploymentPage';

export const router = [
  // knm:entries
  { id: 'sign-in', path: SIGN_IN_PATH, element: <SignInPage /> },
  { id: 'create-deployment', path: AFTER_SIGN_IN_PATH, element: <RequireAuth><CreateDeploymentPage /></RequireAuth> },
  // knm:entries-end
];

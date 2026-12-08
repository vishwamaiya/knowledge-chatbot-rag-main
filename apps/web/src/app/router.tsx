// Scaffold-owned glue file (STORY-105). Modules register at the markers below; do not edit the marked lines by hand.
// knm:imports
import { RequireAuth, SIGN_IN_PATH } from '../auth/RequireAuth';
import { AFTER_SIGN_IN_PATH, SignInPage } from '../auth/SignInPage';
import { CreateDeploymentPage } from '../deployments/CreateDeploymentPage';
import { DeploymentsPage } from '../deployments/DeploymentsPage';
import { DOCUMENTS_ROUTE, NEW_DEPLOYMENT_PATH } from '../deployments/paths';
import { DocumentsPage } from '../documents/DocumentsPage';

export const router = [
  // knm:entries
  { id: 'sign-in', path: SIGN_IN_PATH, element: <SignInPage /> },
  { id: 'deployments', path: AFTER_SIGN_IN_PATH, element: <RequireAuth><DeploymentsPage /></RequireAuth> },
  { id: 'create-deployment', path: NEW_DEPLOYMENT_PATH, element: <RequireAuth><CreateDeploymentPage /></RequireAuth> },
  { id: 'documents', path: DOCUMENTS_ROUTE, element: <RequireAuth><DocumentsPage /></RequireAuth> },
  // knm:entries-end
];

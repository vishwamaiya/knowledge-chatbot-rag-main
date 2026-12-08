export const DEPLOYMENTS_PATH = '/admin/deployments';
export const NEW_DEPLOYMENT_PATH = '/admin/deployments/new';
export const DOCUMENTS_ROUTE = '/admin/deployments/:deploymentId/documents';
export const documentsPath = (deploymentId: string): string => `/admin/deployments/${encodeURIComponent(deploymentId)}/documents`;

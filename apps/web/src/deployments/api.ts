import { api, setAuthToken } from '../api/client';
import type { components } from '../api/schema';
import { currentToken } from '../auth/firebaseClient';

export type NewDeployment = components['schemas']['DeploymentCreate'];
export type Deployment = components['schemas']['DeploymentOut'];
export type DeploymentSummary = components['schemas']['DeploymentSummary'];
export type FieldErrors = Partial<Record<keyof NewDeployment, string>>;
export type CreateResult = { ok: true; deployment: Deployment } | { ok: false; message: string; fields: FieldErrors };

const GENERIC = 'Could not create the deployment. Try again.';
const MESSAGES: Record<number, string> = {
  401: 'Your session is no longer valid. Sign out and sign in again.',
  403: 'This company account cannot create deployments.',
  422: 'Check the highlighted fields.'
};

// the API's error envelope: details name the invalid body fields
function fieldErrors(error: unknown): FieldErrors {
  const details = (error as { details?: { loc?: unknown[] }[] } | undefined)?.details;
  const fields: FieldErrors = {};
  for (const detail of Array.isArray(details) ? details : []) {
    const name = detail.loc?.[1];
    if (name === 'persona_name') fields.persona_name = 'Persona name is not valid.';
    if (name === 'persona_system_prompt') fields.persona_system_prompt = 'Persona system prompt is not valid.';
  }
  return fields;
}

/** null when the list cannot be loaded. */
export async function listDeployments(): Promise<DeploymentSummary[] | null> {
  try {
    setAuthToken(await currentToken());
    const { data } = await api.GET('/deployments');
    return data ?? null;
  } catch {
    return null;
  }
}

export async function createDeployment(input: NewDeployment): Promise<CreateResult> {
  try {
    setAuthToken(await currentToken());                                      // ID tokens expire after an hour
    const { data, error, response } = await api.POST('/deployments', { body: input });
    if (data) return { ok: true, deployment: data };
    return { ok: false, message: MESSAGES[response.status] ?? GENERIC, fields: fieldErrors(error) };
  } catch {
    return { ok: false, message: GENERIC, fields: {} };
  }
}

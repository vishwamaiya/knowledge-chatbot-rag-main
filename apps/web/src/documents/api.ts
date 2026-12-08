import { api, setAuthToken } from '../api/client';
import type { components } from '../api/schema';
import { currentToken } from '../auth/firebaseClient';

export type DocumentInfo = components['schemas']['DocumentOut'];
export type UploadResult = { ok: true; document: DocumentInfo } | { ok: false; message: string };

const GENERIC = 'Could not upload the file. Try again.';
const MESSAGES: Record<number, string> = {
  401: 'Your session is no longer valid. Sign out and sign in again.',
  403: 'This company account cannot upload documents.',
  404: 'This deployment or document no longer exists.'
};

/** null when the list cannot be loaded. */
export async function listDocuments(deploymentId: string): Promise<DocumentInfo[] | null> {
  try {
    setAuthToken(await currentToken());
    const { data } = await api.GET('/deployments/{deployment_id}/documents', { params: { path: { deployment_id: deploymentId } } });
    return data ?? null;
  } catch {
    return null;
  }
}

// The API validates the file: a rejected re-upload has effects there, so nothing is filtered out here.
const multipart = (file: File) => ({
  body: { file: file as unknown as string },
  bodySerializer: () => {
    const form = new FormData();
    form.append('file', file, file.name);
    return form;
  }
});

/** Uploads a new file, or, with documentId, replaces that document. */
export async function sendDocument(deploymentId: string, file: File, documentId?: string): Promise<UploadResult> {
  try {
    setAuthToken(await currentToken());
    const { data, error, response } = documentId
      ? await api.PUT('/deployments/{deployment_id}/documents/{document_id}', {
          params: { path: { deployment_id: deploymentId, document_id: documentId } }, ...multipart(file)
        })
      : await api.POST('/deployments/{deployment_id}/documents', { params: { path: { deployment_id: deploymentId } }, ...multipart(file) });
    if (data) return { ok: true, document: data };
    const message = (error as { message?: unknown } | undefined)?.message;
    return { ok: false, message: typeof message === 'string' ? message : MESSAGES[response.status] ?? GENERIC };
  } catch {
    return { ok: false, message: GENERIC };
  }
}

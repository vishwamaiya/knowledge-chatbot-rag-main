/** @jest-environment jsdom */
import React from 'react';
import { act, fireEvent, screen } from '@testing-library/react';
import { Route, Routes } from 'react-router-dom';
import { api } from '../../src/api/client';
import { DeploymentsPage } from '../../src/deployments/DeploymentsPage';
import { DOCUMENTS_ROUTE, documentsPath } from '../../src/deployments/paths';
import { DocumentsPage } from '../../src/documents/DocumentsPage';
import { renderApp } from '../../src/testing/render';

jest.mock('../../src/api/client', () => ({ api: { GET: jest.fn(), POST: jest.fn(), PUT: jest.fn() }, setAuthToken: jest.fn() }));
jest.mock('../../src/auth/firebaseClient', () => ({
  isConfigured: () => true, signIn: jest.fn(), signOut: jest.fn(), currentToken: jest.fn().mockResolvedValue('t'),
  subscribeToSession: (listener: (s: unknown) => void) => { listener({ email: 'a@example.com', token: 't' }); return () => undefined; }
}));

const get = api.GET as unknown as jest.Mock;
const post = api.POST as unknown as jest.Mock;
const put = api.PUT as unknown as jest.Mock;
const faq = { id: 'd1', filename: 'faq.md', type: 'md', version: 1, uploaded_at: 'now', indexed: true };
const old = { ...faq, id: 'd2', filename: 'old.txt', type: 'txt', indexed: false };

beforeEach(() => { jest.clearAllMocks(); get.mockResolvedValue({ data: [faq, old] }); });

const settle = () => act(async () => { await new Promise((done) => setTimeout(done, 0)); });
const open = async () => {
  renderApp(<Routes><Route path={DOCUMENTS_ROUTE} element={<DocumentsPage />} /></Routes>, { route: documentsPath('dep') });
  await settle();
};
const click = async (name: string) => { await act(async () => { fireEvent.click(screen.getByRole('button', { name })); }); await settle(); };
const choose = (label: string, ...names: string[]) =>
  fireEvent.change(screen.getByLabelText(label), { target: { files: names.map((n) => new File(['text'], n)) } });

it('lists the documents with their version and status', async () => {
  await open();
  expect(get).toHaveBeenCalledWith('/deployments/{deployment_id}/documents', { params: { path: { deployment_id: 'dep' } } });
  expect(screen.getByRole('row', { name: /faq.md v1 Indexed/ })).toBeInTheDocument();
  expect(screen.getByRole('row', { name: /old.txt v1 Not used in answers/ })).toBeInTheDocument();
});

it('uploads each new file as multipart and shows its own result', async () => {
  post.mockResolvedValueOnce({ data: { ...faq, filename: 'a.md' }, response: { status: 201 } })
    .mockResolvedValueOnce({ error: { error: 'unsupported-type', message: 'Only .txt and .md files are accepted.' }, response: { status: 415 } });
  await open();
  choose('Choose files', 'a.md', 'b.pdf');
  await click('Upload');
  expect(screen.getByText(/a.md: Indexed \(v1\)/)).toBeInTheDocument();
  expect(screen.getByText(/b.pdf: Only .txt and .md files are accepted./)).toBeInTheDocument();
  const form = post.mock.calls[0][1].bodySerializer() as FormData;
  expect((form.get('file') as File).name).toBe('a.md');
});

it('warns before a matching name replaces a document, and can be cancelled', async () => {
  post.mockResolvedValue({ data: { ...faq, version: 2 }, response: { status: 200 } });
  await open();
  choose('Choose files', 'faq.md');
  await click('Upload');
  expect(screen.getByText(/stops being used for answers/)).toBeInTheDocument();
  await click('Cancel');
  expect(post).not.toHaveBeenCalled();
  choose('Choose files', 'faq.md');
  await click('Upload');
  await click('Continue');
  expect(screen.getByText(/faq.md: Indexed \(v2\)/)).toBeInTheDocument();
});

it('replaces a chosen document and reloads the list', async () => {
  put.mockResolvedValue({ error: {}, response: { status: 404 } });
  await open();
  await click('Replace faq.md');
  choose('New file', 'newer.md');
  await click('Re-upload');
  expect(put.mock.calls[0][1].params.path).toEqual({ deployment_id: 'dep', document_id: 'd1' });
  expect(screen.getByText(/newer.md: This deployment or document no longer exists./)).toBeInTheDocument();
  expect(get).toHaveBeenCalledTimes(2);
});

it('says so when an upload or the list fails', async () => {
  post.mockRejectedValue(new TypeError('network'));
  await open();
  choose('Choose files', 'a.md');
  get.mockResolvedValue({ error: {} });
  await click('Upload');
  expect(screen.getByText(/a.md: Could not upload the file. Try again./)).toBeInTheDocument();
  expect(screen.getByText(/Could not load the documents/)).toBeInTheDocument();
});

it('links each of the company deployments to its documents', async () => {
  get.mockResolvedValue({ data: [{ id: 'dep', persona_name: 'Aria', created_at: 'now' }] });
  renderApp(<DeploymentsPage />);
  await settle();
  expect(screen.getByRole('link', { name: 'Documents of Aria' })).toHaveAttribute('href', documentsPath('dep'));
});

it.each([
  [{ data: [] }, 'You have no deployments yet.'],
  [{ error: {} }, 'Could not load your deployments. Reload the page to try again.']
])('shows the empty and failed deployment list', async (reply, message) => {
  get.mockResolvedValue(reply);
  renderApp(<DeploymentsPage />);
  await settle();
  expect(screen.getByText(message)).toBeInTheDocument();
});

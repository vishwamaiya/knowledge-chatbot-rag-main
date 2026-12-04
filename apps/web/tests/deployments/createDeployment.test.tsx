/** @jest-environment jsdom */
import React from 'react';
import { act, fireEvent, screen } from '@testing-library/react';
import { api, setAuthToken } from '../../src/api/client';
import * as firebase from '../../src/auth/firebaseClient';
import { CreateDeploymentPage } from '../../src/deployments/CreateDeploymentPage';
import { renderApp } from '../../src/testing/render';

jest.mock('../../src/api/client', () => ({ api: { POST: jest.fn() }, setAuthToken: jest.fn() }));
jest.mock('../../src/auth/firebaseClient', () => ({
  isConfigured: () => true, signIn: jest.fn(), signOut: jest.fn(), currentToken: jest.fn(),
  subscribeToSession: (listener: (s: unknown) => void) => { listener({ email: 'a@example.com', token: 'old' }); return () => undefined; }
}));

const post = api.POST as unknown as jest.Mock;
const client = jest.mocked(firebase);
const deployment = { id: '1', persona_name: 'Aria', persona_system_prompt: 'Be kind.', embed_key: 'emb_abc', max_history_turns: 10, rate_limit_per_minute: 10, created_at: 'now' };

beforeEach(() => { jest.clearAllMocks(); client.currentToken.mockResolvedValue('fresh'); });

const type = (label: RegExp, value: string) => fireEvent.change(screen.getByLabelText(label), { target: { value } });
const click = (name: string) => act(async () => { fireEvent.click(screen.getByRole('button', { name })); });
const fill = () => { type(/persona name/i, ' Aria '); type(/persona system prompt/i, 'Be kind.'); };

it('shows the defaults read-only', () => {
  renderApp(<CreateDeploymentPage />);
  expect(screen.getByText('Max history turns: 10 (default)')).toBeInTheDocument();
  expect(screen.getByText('Rate limit per minute: 10 (default)')).toBeInTheDocument();
});

it('requires a persona name and prompt and sends nothing without them', async () => {
  renderApp(<CreateDeploymentPage />);
  type(/persona name/i, '   ');
  await click('Create');
  expect(screen.getByText('Persona name is required.')).toBeInTheDocument();
  expect(screen.getByText('Persona system prompt is required.')).toBeInTheDocument();
  expect(post).not.toHaveBeenCalled();
});

it('Cancel clears the form', async () => {
  renderApp(<CreateDeploymentPage />);
  fill();
  await click('Cancel');
  expect(screen.getByLabelText(/persona name/i)).toHaveValue('');
  expect(screen.getByLabelText(/persona system prompt/i)).toHaveValue('');
});

it('creates the deployment with a fresh token and shows the embed key, which can be copied', async () => {
  post.mockResolvedValue({ data: deployment, response: { status: 201 } });
  const writeText = jest.fn().mockResolvedValue(undefined);
  Object.assign(navigator, { clipboard: { writeText } });
  renderApp(<CreateDeploymentPage />);
  fill();
  await click('Create');
  expect(setAuthToken).toHaveBeenLastCalledWith('fresh');
  expect(post).toHaveBeenCalledWith('/deployments', { body: { persona_name: 'Aria', persona_system_prompt: 'Be kind.' } });
  expect(screen.getByRole('heading', { name: 'Deployment created' })).toBeInTheDocument();
  expect(screen.getByText('emb_abc')).toBeInTheDocument();
  expect(screen.getByText('Knowledge base: empty (upload documents next)')).toBeInTheDocument();
  await click('Copy');
  expect(writeText).toHaveBeenCalledWith('emb_abc');
  expect(screen.getByRole('button', { name: 'Copied' })).toBeInTheDocument();
});

it('says so when the key cannot be copied', async () => {
  post.mockResolvedValue({ data: deployment, response: { status: 201 } });
  Object.assign(navigator, { clipboard: { writeText: jest.fn().mockRejectedValue(new Error('denied')) } });
  renderApp(<CreateDeploymentPage />);
  fill();
  await click('Create');
  await click('Copy');
  expect(screen.getByText('Could not copy. Select the key and copy it.')).toBeInTheDocument();
});

it('shows validation errors from the API next to the fields', async () => {
  post.mockResolvedValue({ error: { error: 'validation-error', details: [{ loc: ['body', 'persona_name'] }, { loc: ['body', 'persona_system_prompt'] }] }, response: { status: 422 } });
  renderApp(<CreateDeploymentPage />);
  fill();
  await click('Create');
  expect(screen.getByText('Persona name is not valid.')).toBeInTheDocument();
  expect(screen.getByText('Persona system prompt is not valid.')).toBeInTheDocument();
  expect(screen.getByText('Check the highlighted fields.')).toBeInTheDocument();
});

it.each([
  [401, 'Your session is no longer valid. Sign out and sign in again.'],
  [403, 'This company account cannot create deployments.'],
  [500, 'Could not create the deployment. Try again.']
])('shows a message for status %i and keeps the input', async (status, message) => {
  post.mockResolvedValue({ error: { error: 'x' }, response: { status } });
  renderApp(<CreateDeploymentPage />);
  fill();
  await click('Create');
  expect(screen.getByText(message)).toBeInTheDocument();
  expect(screen.getByLabelText(/persona system prompt/i)).toHaveValue('Be kind.');
});

it('shows a message when the API cannot be reached', async () => {
  post.mockRejectedValue(new TypeError('network'));
  renderApp(<CreateDeploymentPage />);
  fill();
  await click('Create');
  expect(screen.getByText('Could not create the deployment. Try again.')).toBeInTheDocument();
});

it('can sign out', async () => {
  renderApp(<CreateDeploymentPage />);
  await click('Sign out');
  expect(client.signOut).toHaveBeenCalled();
});

/** @jest-environment jsdom */
import React from 'react';
import { act, fireEvent, screen } from '@testing-library/react';
import { Route, Routes } from 'react-router-dom';
import { getAuthToken } from '../../src/api/client';
import { RequireAuth, SIGN_IN_PATH } from '../../src/auth/RequireAuth';
import { AFTER_SIGN_IN_PATH, SignInPage } from '../../src/auth/SignInPage';
import * as firebase from '../../src/auth/firebaseClient';
import { renderApp } from '../../src/testing/render';

jest.mock('../../src/auth/firebaseClient', () => ({
  isConfigured: jest.fn(), signIn: jest.fn(), signOut: jest.fn(), currentToken: jest.fn(), subscribeToSession: jest.fn()
}));

const client = jest.mocked(firebase);
let announce: (session: firebase.Session | null) => void;
const stop = jest.fn();

beforeEach(() => {
  jest.resetAllMocks();
  client.isConfigured.mockReturnValue(true);
  client.subscribeToSession.mockImplementation((listener) => { announce = listener; return stop; });
});

const pages = (route: string) => renderApp(
  <Routes>
    <Route path={SIGN_IN_PATH} element={<SignInPage />} />
    <Route path={AFTER_SIGN_IN_PATH} element={<RequireAuth><p>private page</p></RequireAuth>} />
  </Routes>,
  { route }
);

const enter = (email: string, password: string) => {
  fireEvent.change(screen.getByLabelText(/email/i), { target: { value: email } });
  fireEvent.change(screen.getByLabelText(/password/i), { target: { value: password } });
};
const submit = () => act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Sign in' })); });

it('waits for Firebase, then sends a signed-out user to sign-in', () => {
  pages(AFTER_SIGN_IN_PATH);
  expect(screen.getByText('Loading…')).toBeInTheDocument();
  act(() => announce(null));
  expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
  expect(screen.queryByText('private page')).toBeNull();
});

it('hands every token change to the API client and opens the private page', () => {
  const view = pages(SIGN_IN_PATH);
  act(() => announce(null));
  act(() => announce({ email: 'a@example.com', token: 'first' }));
  expect(screen.getByText('private page')).toBeInTheDocument();
  expect(getAuthToken()).toBe('first');
  act(() => announce({ email: 'a@example.com', token: 'second' }));
  expect(getAuthToken()).toBe('second');
  act(() => announce(null));
  expect(getAuthToken()).toBeNull();
  expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
  view.unmount();
  expect(stop).toHaveBeenCalled();
});

it('signs in with the trimmed email and the password', async () => {
  pages(SIGN_IN_PATH);
  act(() => announce(null));
  enter(' a@example.com ', 'secret');
  await submit();
  expect(client.signIn).toHaveBeenCalledWith('a@example.com', 'secret');
});

it('shows one message when sign-in fails', async () => {
  client.signIn.mockRejectedValue(new Error('auth/wrong-password'));
  pages(SIGN_IN_PATH);
  act(() => announce(null));
  enter('a@example.com', 'wrong');
  await submit();
  expect(screen.getByRole('alert')).toHaveTextContent('Sign in failed. Check your email and password.');
  expect(screen.queryByText(/wrong-password/)).toBeNull();
});

it('says so when Firebase is not configured', async () => {
  client.isConfigured.mockReturnValue(false);
  pages(SIGN_IN_PATH);
  act(() => announce(null));
  enter('a@example.com', 'secret');
  await submit();
  expect(screen.getByRole('alert')).toHaveTextContent('Sign-in is not configured');
  expect(client.signIn).not.toHaveBeenCalled();
});

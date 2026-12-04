/** @jest-environment node */
export {};  // a module: its names stay local

const config = { apiKey: 'k', authDomain: 'd', projectId: 'p', appId: 'a' };
const sdk = { getAuth: jest.fn(), onIdTokenChanged: jest.fn(), signInWithEmailAndPassword: jest.fn(), signOut: jest.fn() };
const initializeApp = jest.fn(() => ({}));
jest.mock('firebase/app', () => ({ initializeApp }));
jest.mock('firebase/auth', () => sdk);

const auth: { currentUser: { getIdToken: () => Promise<string> } | null } = { currentUser: null };
const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

async function load(configured = true) {
  jest.resetModules();
  jest.doMock('../../src/testing/firebaseConfig.stub', () => ({ firebaseConfig: configured ? config : { ...config, appId: '' } }));
  return import('../../src/auth/firebaseClient');
}

beforeEach(() => { jest.clearAllMocks(); auth.currentUser = null; sdk.getAuth.mockReturnValue(auth); });

it('without configuration reports signed out and never initialises Firebase', async () => {
  const client = await load(false);
  const listener = jest.fn();
  client.subscribeToSession(listener)();
  expect(listener).toHaveBeenCalledWith(null);
  await expect(client.signIn('a@example.com', 'x')).rejects.toThrow('not configured');
  expect(initializeApp).not.toHaveBeenCalled();
});

it('signs in and out, initialising Firebase once', async () => {
  const client = await load();
  await client.signIn('a@example.com', 'x');
  await client.signOut();
  expect(sdk.signInWithEmailAndPassword).toHaveBeenCalledWith(auth, 'a@example.com', 'x');
  expect(sdk.signOut).toHaveBeenCalledWith(auth);
  expect(initializeApp).toHaveBeenCalledTimes(1);
});

it('gives the current ID token, or null when signed out', async () => {
  const client = await load();
  expect(await client.currentToken()).toBeNull();
  auth.currentUser = { getIdToken: async () => 'fresh' };
  expect(await client.currentToken()).toBe('fresh');
});

it('reports each session with its token until stopped', async () => {
  const unsubscribe = jest.fn();
  sdk.onIdTokenChanged.mockReturnValue(unsubscribe);
  const client = await load();
  const listener = jest.fn();
  const stop = client.subscribeToSession(listener);
  await settle();
  const change = sdk.onIdTokenChanged.mock.calls[0][1];
  change({ email: 'a@example.com', getIdToken: async () => 't1' });
  await settle();
  change(null);
  change({ email: 'a@example.com', getIdToken: async () => { throw new Error('revoked'); } });
  await settle();
  expect(listener.mock.calls).toEqual([[{ email: 'a@example.com', token: 't1' }], [null], [null]]);
  stop();
  change(null);
  expect(unsubscribe).toHaveBeenCalled();
  expect(listener).toHaveBeenCalledTimes(3);
});

it('does not subscribe when stopped before Firebase has loaded', async () => {
  const client = await load();
  client.subscribeToSession(jest.fn())();
  await settle();
  expect(sdk.onIdTokenChanged).not.toHaveBeenCalled();
});

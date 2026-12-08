import { waitFor } from '@testing-library/react';
import { mountWidget, RATE_FAILED, RATE_LIMITED, SEND_FAILED, START_FAILED, UNAVAILABLE } from '../../src/widget/widget';

const OPENING = 'I am Aria, please tell me your name, also please state your query.';
const reply = (status: number, body: object = {}) => ({ ok: status < 300, status, json: async () => body }) as Response;
const session = (id: string) => reply(201, { session_id: id, persona_name: 'Aria', opening_message: OPENING });

function setup(...responses: Response[]) {
  const fetchImpl = jest.fn();
  responses.forEach((r) => fetchImpl.mockResolvedValueOnce(r));
  const root = mountWidget({ embedKey: 'key-1', apiBase: 'https://host/api', fetchImpl }).shadowRoot!;
  const get = <T extends Element = HTMLElement>(selector: string) => root.querySelector<T & HTMLElement>(selector)!;
  const bubbles = () => [...root.querySelectorAll('.log p')].map((p) => p.textContent);
  const input = () => get<HTMLInputElement>('input');
  const open = () => get('.launcher').click();
  const send = (text: string) => { input().value = text; get('button[type=submit]').click(); };
  return { fetchImpl, root, get, bubbles, input, open, send };
}

afterEach(() => { document.body.innerHTML = ''; });

it('shows only a button until opened, then starts a session and shows the persona and opening prompt', async () => {
  const w = setup(session('s1'));
  expect(w.get('.launcher')).not.toBeNull();
  expect(w.fetchImpl).not.toHaveBeenCalled();
  w.open();
  await waitFor(() => expect(w.bubbles()).toEqual([OPENING]));
  expect(w.get('h2').textContent).toBe('Aria');
  expect(w.input().disabled).toBe(false);
  const [url, init] = w.fetchImpl.mock.calls[0];
  expect(url).toBe('https://host/api/chat/sessions');
  expect(JSON.parse(init.body)).toEqual({ embed_key: 'key-1' });
});

it('shows messages as text, and reopening starts a new empty session', async () => {
  const w = setup(session('s1'), reply(200, { answer: '<b>May</b>', sources: [] }), session('s2'));
  w.open();
  await waitFor(() => expect(w.input().disabled).toBe(false));
  w.send('<img src=x>');
  await waitFor(() => expect(w.bubbles()).toEqual([OPENING, '<img src=x>', '<b>May</b>']));
  expect(w.root.querySelector('img, b')).toBeNull();
  expect(w.fetchImpl.mock.calls[1][0]).toBe('https://host/api/chat/sessions/s1/messages');
  w.get('.close').click();
  expect(w.root.querySelector('.panel')).toBeNull();
  w.open();
  await waitFor(() => expect(w.bubbles()).toEqual([OPENING]));
  expect(w.fetchImpl).toHaveBeenCalledTimes(3);
});

it('names the sources under an answer that has them, as text only', async () => {
  const w = setup(session('s1'), reply(200, { answer: 'In May.', sources: ['faq.md', '<b>.md'] }), reply(200, { answer: 'No idea.', sources: [] }));
  w.open();
  await waitFor(() => expect(w.input().disabled).toBe(false));
  w.send('When?');
  await waitFor(() => expect(w.get('.sources')?.textContent).toBe('Sources: faq.md, <b>.md'));
  expect(w.root.querySelector('b, a')).toBeNull();
  w.send('Why?');
  await waitFor(() => expect(w.bubbles()).toContain('No idea.'));
  expect(w.root.querySelectorAll('.sources')).toHaveLength(1);
});

it('says chat is unavailable for an unknown key and keeps input disabled', async () => {
  const w = setup(reply(404));
  w.open();
  await waitFor(() => expect(w.get('.notice').textContent).toBe(UNAVAILABLE));
  expect(w.get('h2').textContent).toBe('Chat');
  expect(w.input().disabled).toBe(true);
});

it('keeps the typed text after a failed message, and turns unavailable if the deployment goes away', async () => {
  const w = setup(session('s1'), reply(502), reply(404));
  w.open();
  await waitFor(() => expect(w.input().disabled).toBe(false));
  w.send('When?');
  await waitFor(() => expect(w.get('.notice').textContent).toBe(SEND_FAILED));
  expect(w.input().value).toBe('When?');
  expect(w.bubbles()).toEqual([OPENING]);
  w.send('When?');
  await waitFor(() => expect(w.get('.notice').textContent).toBe(UNAVAILABLE));
  expect(w.input().disabled).toBe(true);
});

it('reports a session that could not be started', async () => {
  const w = setup(reply(500));
  w.open();
  await waitFor(() => expect(w.get('.notice').textContent).toBe(START_FAILED));
  expect(w.input().disabled).toBe(true);
});

const answered = (id: string) => reply(200, { message_id: id, answer: `answer ${id}`, sources: [] });

it('puts thumbs under each reply only, and saves, switches and keeps a rating', async () => {
  const w = setup(session('s1'), answered('m1'), reply(204), reply(204), answered('m2'));
  const thumbs = () => [...w.root.querySelectorAll<HTMLButtonElement>('.thumbs button')];
  const pressed = () => thumbs().map((b) => b.getAttribute('aria-pressed') === 'true');
  w.open();
  await waitFor(() => expect(w.input().disabled).toBe(false));
  expect(thumbs()).toHaveLength(0);
  w.send('When?');
  await waitFor(() => expect(thumbs().map((b) => b.getAttribute('aria-label'))).toEqual(['Thumbs up', 'Thumbs down']));
  expect(pressed()).toEqual([false, false]);

  thumbs()[0].click();
  expect(thumbs().every((b) => b.disabled)).toBe(true);
  await waitFor(() => expect(pressed()).toEqual([true, false]));
  const [url, init] = w.fetchImpl.mock.calls[2];
  expect(url).toBe('https://host/api/chat/sessions/s1/messages/m1/feedback');
  expect(JSON.parse(init.body)).toEqual({ embed_key: 'key-1', feedback: 'up' });

  thumbs()[0].click();
  expect(w.fetchImpl).toHaveBeenCalledTimes(3);
  thumbs()[1].click();
  await waitFor(() => expect(pressed()).toEqual([false, true]));

  w.send('Why?');
  await waitFor(() => expect(thumbs()).toHaveLength(4));
  expect(pressed()).toEqual([false, true, false, false]);
});

it.each([502, 404])('keeps the earlier rating and the chat usable when saving fails with %i', async (status) => {
  const w = setup(session('s1'), answered('m1'), reply(204), reply(status), reply(204));
  const thumb = (name: string) => w.get<HTMLButtonElement>(`[aria-label="Thumbs ${name}"]`);
  w.open();
  await waitFor(() => expect(w.input().disabled).toBe(false));
  w.send('When?');
  await waitFor(() => expect(thumb('up')).not.toBeNull());
  thumb('up').click();
  await waitFor(() => expect(thumb('up').getAttribute('aria-pressed')).toBe('true'));
  thumb('down').click();
  await waitFor(() => expect(w.get('.notice').textContent).toBe(RATE_FAILED));
  expect(thumb('up').getAttribute('aria-pressed')).toBe('true');
  expect(thumb('down').getAttribute('aria-pressed')).toBe('false');
  expect(w.input().disabled).toBe(false);
  thumb('down').click();
  await waitFor(() => expect(thumb('down').getAttribute('aria-pressed')).toBe('true'));
  expect(w.get('.notice').textContent).toBe('');
});

it('asks the visitor to wait on 429, keeps the text and the conversation, and clears the message on the next send', async () => {
  const answered = (id: string) => reply(200, { message_id: id, answer: 'May.', sources: [] });
  const w = setup(session('s1'), answered('m1'), reply(429, { error: 'rate-limited' }), answered('m2'));
  w.open();
  await waitFor(() => expect(w.input().disabled).toBe(false));
  w.send('When does it start?');
  await waitFor(() => expect(w.bubbles()).toEqual([OPENING, 'When does it start?', 'May.']));
  w.send('Is there parking?');
  await waitFor(() => expect(w.get('.notice').textContent).toBe(RATE_LIMITED));
  expect(w.input().value).toBe('Is there parking?');
  expect(w.input().disabled).toBe(false);
  expect(w.bubbles()).toEqual([OPENING, 'When does it start?', 'May.']);
  expect(w.fetchImpl).toHaveBeenCalledTimes(3);
  w.send('Is there parking?');
  expect(w.get('.notice').textContent).toBe('');
  await waitFor(() => expect(w.bubbles()).toHaveLength(5));
});

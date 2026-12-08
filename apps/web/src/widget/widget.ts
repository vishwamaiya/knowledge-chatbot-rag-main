// The chat widget (REQ-025, REQ-030, REQ-031). No framework: it runs on company pages, inside a shadow root so styles do not mix.
// Nothing is kept between openings: every open starts a new session, and message text is only ever set as text.
import type { components } from '../api/schema';
import { styles } from './styles';

type Session = components['schemas']['SessionOut'];
type Answer = components['schemas']['AnswerOut'];

export interface WidgetOptions {
  embedKey: string;
  apiBase: string;
  fetchImpl?: typeof fetch;
}

export const UNAVAILABLE = 'Chat is unavailable.';
export const START_FAILED = 'Something went wrong. Close the chat and try again.';
export const SEND_FAILED = 'Your message was not answered. Please try again.';
export const RATE_LIMITED = "You're sending messages quickly. Please wait a moment and try again.";
export const RATE_FAILED = 'Your rating was not saved. Please try again.';

class RequestFailed extends Error {
  constructor(readonly status: number) { super(`request failed: ${status}`); }
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, props: Partial<HTMLElementTagNameMap[K]> = {}, ...children: Node[]): HTMLElementTagNameMap[K] {
  const node: HTMLElementTagNameMap[K] = document.createElement(tag);
  Object.assign(node, props);
  node.append(...children);
  return node;
}

export function mountWidget({ embedKey, apiBase, fetchImpl }: WidgetOptions): HTMLElement {
  const host = el('div');
  const root = host.attachShadow({ mode: 'open' });
  const launcher = el('button', { type: 'button', className: 'launcher', textContent: 'Chat' });
  root.append(el('style', { textContent: styles }), launcher);
  document.body.append(host);

  async function post<T>(path: string, body: object): Promise<T> {
    const response = await (fetchImpl ?? fetch)(`${apiBase}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      credentials: 'omit'
    });
    if (!response.ok) throw new RequestFailed(response.status);
    return (response.status === 204 ? undefined : await response.json()) as T;
  }

  // Each opening builds its own panel, so a reply that arrives after closing changes only the discarded one.
  function open() {
    const title = el('h2', { textContent: 'Chat' });
    const close = el('button', { type: 'button', className: 'close', textContent: '×', ariaLabel: 'Close chat' });
    const log = el('div', { className: 'log' });
    log.setAttribute('role', 'log');
    const notice = el('p', { className: 'notice' });
    notice.setAttribute('role', 'status');
    const input = el('input', { type: 'text', placeholder: 'Your message', ariaLabel: 'Your message', maxLength: 2000, disabled: true });
    const send = el('button', { type: 'submit', textContent: 'Send', disabled: true });
    const form = document.createElement('form');
    form.append(input, send);
    const panel = el('section', { className: 'panel', ariaLabel: 'Chat' }, el('header', {}, title, close), log, notice, form);

    let sessionId = '';
    const enable = (on: boolean) => { input.disabled = send.disabled = !on; };
    const say = (who: 'bot' | 'visitor', text: string) => {
      const bubble = el('p', { className: who, textContent: text });
      log.append(bubble);
      log.scrollTop = log.scrollHeight;
      return bubble;
    };
    // Thumbs under one stored reply. A thumb shows as selected only once its rating is saved.
    const thumbs = (messageId: string) => {
      const path = `/chat/sessions/${encodeURIComponent(sessionId)}/messages/${encodeURIComponent(messageId)}/feedback`;
      const buttons = (['up', 'down'] as const).map((value) => {
        const button = el('button', { type: 'button', textContent: value === 'up' ? '👍' : '👎' });
        button.setAttribute('aria-label', `Thumbs ${value}`);
        button.setAttribute('aria-pressed', 'false');
        button.addEventListener('click', async () => {
          if (button.getAttribute('aria-pressed') === 'true') return;
          buttons.forEach((b) => { b.disabled = true; });
          if (notice.textContent === RATE_FAILED) notice.textContent = '';
          try {
            await post<void>(path, { embed_key: embedKey, feedback: value });
            buttons.forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
          } catch {
            notice.textContent = RATE_FAILED;
          }
          buttons.forEach((b) => { b.disabled = false; });
        });
        return button;
      });
      log.append(el('div', { className: 'thumbs' }, ...buttons));
      log.scrollTop = log.scrollHeight;
    };
    const unavailable = () => {
      title.textContent = 'Chat';
      notice.textContent = UNAVAILABLE;
      enable(false);
    };

    close.addEventListener('click', () => {
      panel.remove();
      launcher.hidden = false;
      launcher.focus();
    });
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const text = input.value.trim();
      if (!text || send.disabled) return;
      const bubble = say('visitor', text);
      input.value = '';
      notice.textContent = '';
      enable(false);
      try {
        const reply = await post<Answer>(`/chat/sessions/${encodeURIComponent(sessionId)}/messages`, { embed_key: embedKey, text });
        const answer = say('bot', reply.answer);
        if (reply.sources.length) {
          answer.append(el('span', { className: 'sources', textContent: `Sources: ${reply.sources.join(', ')}` }));
        }
        thumbs(reply.message_id);
      } catch (error) {
        if (error instanceof RequestFailed && error.status === 404) return unavailable();
        bubble.remove();
        input.value = text;
        notice.textContent = error instanceof RequestFailed && error.status === 429 ? RATE_LIMITED : SEND_FAILED;
      }
      enable(true);
      input.focus();
    });

    launcher.hidden = true;
    root.append(panel);
    post<Session>('/chat/sessions', { embed_key: embedKey }).then(
      (session) => {
        sessionId = session.session_id;
        title.textContent = session.persona_name;
        say('bot', session.opening_message);
        enable(true);
        input.focus();
      },
      (error) => {
        if (error instanceof RequestFailed && error.status === 404) unavailable();
        else notice.textContent = START_FAILED;
      }
    );
  }

  launcher.addEventListener('click', open);
  return host;
}

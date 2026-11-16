import { esc } from '../../shared/components.js?v=1';
import { button } from '../../shared/form.js?v=1';

export const meta = { code: 'S05', name: 'Widget opening prompt', side: 'widget', icon: 'home', roles: ['visitor'] };

export function render({ data }) {
  const d = data.deployment;
  return `<div class="card">
    <h1>${esc(d.personaName)}</h1>
    <p><strong>${esc(d.personaName)}:</strong> I am ${esc(d.personaName)}, please tell me your name, also please state your query.</p>
    <label class="field"><span>Your message</span><input value="${esc(data.chat.visitorName)}, ${esc(data.chat.question)}" readonly data-toast="Typing would fill the message."></label>
    ${button('Send', { primary: true, action: 'send' })}
  </div>`;
}

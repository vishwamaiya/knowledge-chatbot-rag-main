import { esc } from '../../shared/components.js?v=1';
import { button } from '../../shared/form.js?v=1';

export const meta = { code: 'S06', name: 'Chat answer with sources', side: 'widget', icon: 'home', roles: ['visitor'] };

export function render({ data }) {
  const c = data.chat, d = data.deployment;
  const mark = (v) => (c.feedback === v ? ' btn-primary' : '');
  return `<div class="card">
    <h1>${esc(d.personaName)}</h1>
    <p><strong>${esc(c.visitorName)}:</strong> ${esc(c.question)}</p>
    <p><strong>${esc(d.personaName)}:</strong> ${esc(c.answer)}</p>
    <p><small>Source: ${esc(c.source)}</small></p>
    <div class="row">
      <button class="btn${mark('up')}" data-action="thumbs-up" aria-label="Thumbs up">👍</button>
      <button class="btn${mark('down')}" data-toast="Thumbs down would save feedback 'down' on this answer." aria-label="Thumbs down">👎</button>
    </div>
    ${c.feedback === 'up' ? '<p><small>Feedback saved: up. The visitor can change it.</small></p>' : ''}
    ${button('Ask: ' + c.unsupportedQuestion, { action: 'ask-unsupported' })}
  </div>`;
}

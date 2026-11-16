import { pageHead, esc, badge } from '../../shared/components.js?v=1';
import { button } from '../../shared/form.js?v=1';

export const meta = { code: 'S02', name: 'Deployment created', side: 'admin', icon: 'home', roles: ['admin'] };

export function render({ data }) {
  const d = data.deployment;
  return `${pageHead('Deployment created')}
  <div class="card">
    <p>Persona: <strong>${esc(d.personaName)}</strong></p>
    <p>Embed key: <code>${esc(d.embedKey)}</code> ${button('Copy', { toast: 'Copy would put the embed key on the clipboard.' })}</p>
    <p>Knowledge base: ${badge('empty', 'warn')} (upload documents next)</p>
    ${button('Upload documents', { primary: true, action: 'go-upload' })}
  </div>`;
}

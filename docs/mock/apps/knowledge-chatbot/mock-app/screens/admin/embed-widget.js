import { pageHead, esc, badge } from '../../shared/components.js?v=1';
import { button } from '../../shared/form.js?v=1';

export const meta = { code: 'S04', name: 'Embed widget', side: 'admin', icon: 'home', roles: ['admin'] };

export function render({ data }) {
  const d = data.deployment;
  return `${pageHead('Embed widget')}
  <div class="card">
    <p>Persona: <strong>${esc(d.personaName)}</strong> · Knowledge base: ${badge(data.kb.count + ' documents', 'good')}</p>
    <p>Embed key: <code>${esc(d.embedKey)}</code></p>
    <p>${button('Copy embed code', { notDefined: 'The exact embed snippet (script tag or React component props) is not defined in the spec. It only says the widget embeds using the embed key.' })}</p>
    ${button('Open the widget as a visitor', { primary: true, action: 'open-widget' })}
  </div>`;
}

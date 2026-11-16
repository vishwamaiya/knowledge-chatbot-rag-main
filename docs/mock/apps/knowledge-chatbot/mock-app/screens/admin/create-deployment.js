import { pageHead, esc } from '../../shared/components.js?v=1';
import { input, button } from '../../shared/form.js?v=1';

export const meta = { code: 'S01', name: 'Create deployment', side: 'admin', icon: 'home', roles: ['admin'] };

export function render({ data }) {
  const d = data.deployment;
  return `${pageHead('Create deployment')}
  <div class="card">
    ${input('Persona name', d.personaName, { required: true, toast: 'Persona name would be saved with the deployment.' })}
    <label class="field"><span>Persona system prompt *</span><textarea rows="4" data-toast="Persona system prompt would be saved with the deployment.">${esc(d.prompt)}</textarea></label>
    ${input('Max history turns', d.maxHistory + ' (default)', { toast: 'Max history turns defaults to 10.' })}
    ${input('Rate limit per minute', d.rateLimit + ' (default)', { toast: 'Rate limit per minute defaults to 10.' })}
    <div class="row">
      ${button('Cancel', { toast: 'Cancel would close the form and create nothing.' })}
      ${button('Create', { primary: true, action: 'create' })}
    </div>
    <p><small>If the persona name or prompt is empty, an inline message shows and no deployment is created.</small></p>
    <p><a href="#" data-not-defined="How the company admin signs in is not defined: the scope matrix lists Admin Authentication (CHAT-025) but the functional requirements say there is no login.">Admin sign-in</a></p>
  </div>`;
}

import { esc } from '../../shared/components.js?v=1';

export const meta = { code: 'S07', name: "Widget I don't know answer", side: 'widget', icon: 'home', roles: ['visitor'] };

export function render({ data }) {
  const c = data.chat, d = data.deployment;
  return `<div class="card">
    <h1>${esc(d.personaName)}</h1>
    <p><strong>${esc(c.visitorName)}:</strong> ${esc(c.unsupportedQuestion)}</p>
    <p><strong>${esc(d.personaName)}:</strong> ${esc(c.unknownAnswer)}</p>
    <p><small>No sources are shown because the documents do not support an answer.</small></p>
    <p><a href="#" data-not-defined="Whether the I-don't-know answer shows thumbs up/down, and its exact wording, is not defined; the spec gives only an example.">Rate this answer</a></p>
  </div>`;
}

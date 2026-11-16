import { pageHead, esc, table, badge } from '../../shared/components.js?v=1';
import { button } from '../../shared/form.js?v=1';

export const meta = { code: 'S03', name: 'Upload documents', side: 'admin', icon: 'home', roles: ['admin'] };

export function render({ data }) {
  const k = data.kb;
  const rows = k.files.map((f) => [esc(f.name), esc(f.size), 'v' + f.version, badge(f.result, 'good')]);
  rows.push([esc(k.rejected.name), esc(k.rejected.size), '-', badge('Rejected', 'bad') + ' ' + esc(k.rejected.reason)]);
  return `${pageHead('Upload documents')}
  <div class="card">
    <p>Accepted: <strong>.txt</strong> and <strong>.md</strong>, up to 10 KB each, up to 100 documents per deployment.</p>
    ${table(['File', 'Size', 'Version', 'Result'], rows)}
    <p><small>Uploading a file again re-indexes only that file and raises its version.</small></p>
    ${button('Choose files', { toast: 'Choose files would open the file picker.' })}
    ${button('Upload', { primary: true, action: 'upload' })}
  </div>`;
}

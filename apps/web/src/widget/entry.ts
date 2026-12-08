// Entry of widget.js: <script src="https://<host>/widget.js" data-embed-key="..."></script>
import { mountWidget } from './widget';

const script = document.currentScript as HTMLScriptElement | null;
if (script) {
  const start = () => {
    mountWidget({ embedKey: script.dataset.embedKey ?? '', apiBase: new URL('/api', script.src).href });
  };
  if (document.body) start();
  else document.addEventListener('DOMContentLoaded', start);
}

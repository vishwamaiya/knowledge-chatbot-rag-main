export const styles = `
:host { all: initial; }
* { box-sizing: border-box; font-family: system-ui, sans-serif; font-size: 14px; }
[hidden] { display: none; }
button { cursor: pointer; border: 0; border-radius: 6px; padding: 8px 12px; background: #2b6cb0; color: #fff; }
button:disabled, input:disabled { cursor: default; opacity: 0.5; }
.launcher { position: fixed; right: 20px; bottom: 20px; z-index: 2147483647; border-radius: 24px; padding: 12px 20px; }
.panel { position: fixed; right: 20px; bottom: 20px; z-index: 2147483647; display: flex; flex-direction: column;
  width: min(340px, calc(100vw - 40px)); height: min(480px, calc(100vh - 40px)); background: #fff; color: #1a202c;
  border: 1px solid #cbd5e0; border-radius: 10px; box-shadow: 0 8px 30px rgba(0, 0, 0, 0.2); overflow: hidden; }
header { display: flex; justify-content: space-between; align-items: center; padding: 8px 12px; background: #2b6cb0; color: #fff; }
h2 { margin: 0; font-size: 15px; }
.close { font-size: 20px; padding: 0 6px; }
.log { flex: 1; overflow-y: auto; padding: 12px; display: flex; flex-direction: column; gap: 8px; }
.log p { margin: 0; padding: 8px 10px; border-radius: 8px; max-width: 85%; white-space: pre-wrap; overflow-wrap: anywhere; }
.bot { background: #edf2f7; align-self: flex-start; }
.sources { display: block; margin-top: 4px; font-size: 12px; color: #4a5568; }
.visitor { background: #bee3f8; align-self: flex-end; }
.thumbs { display: flex; gap: 4px; margin-top: -4px; }
.thumbs button { padding: 2px 8px; background: #fff; border: 1px solid #cbd5e0; }
.thumbs button[aria-pressed="true"] { background: #bee3f8; border-color: #2b6cb0; }
.notice { margin: 0; padding: 0 12px 6px; color: #c53030; }
.notice:empty { display: none; }
form { display: flex; gap: 6px; padding: 8px; border-top: 1px solid #e2e8f0; }
input { flex: 1; min-width: 0; padding: 8px; border: 1px solid #cbd5e0; border-radius: 6px; background: #fff; color: #1a202c; }
`;

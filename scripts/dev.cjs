// `npm run dev:all`: runs the API and the web dev server in one terminal. Ctrl+C stops both.
const { spawn, spawnSync } = require('node:child_process');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const api = path.join(root, 'apps', 'api');
const web = path.join(root, 'apps', 'web');
const windows = process.platform === 'win32';
const python = path.join(api, '.venv', windows ? 'Scripts/python.exe' : 'bin/python');

const children = [
  spawn(python, ['-m', 'app.http.server'], { cwd: api, stdio: 'inherit' }),
  spawn(process.execPath, [path.join(web, 'node_modules', 'vite', 'bin', 'vite.js')], { cwd: web, stdio: 'inherit' })
];

let stopping = false;
function stop(code) {
  if (stopping) return;
  stopping = true;
  process.exitCode = code;
  for (const child of children) {
    if (!child.pid || child.exitCode !== null) continue;
    // Windows: /t also ends the reloader's worker process, which would otherwise keep the port.
    if (windows) spawnSync('taskkill', ['/pid', String(child.pid), '/t', '/f'], { stdio: 'ignore' });
    else child.kill('SIGTERM');
  }
}

// If either server stops or fails to start, stop the other one too.
for (const child of children) {
  child.on('exit', (code) => stop(code ?? 0));
  child.on('error', (error) => {
    console.error(error.message);
    stop(1);
  });
}
process.on('SIGINT', () => stop(0));
process.on('SIGTERM', () => stop(0));

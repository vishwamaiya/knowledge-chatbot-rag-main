// Firebase predeploy: copies apps/api/app into the functions source, which is the only folder Firebase uploads.
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
const source = path.join(root, 'apps', 'api', 'app');
const target = path.join(root, 'functions', 'app');

fs.rmSync(target, { recursive: true, force: true });
fs.cpSync(source, target, { recursive: true, filter: (file) => path.basename(file) !== '__pycache__' });
console.log('copied apps/api/app -> functions/app');

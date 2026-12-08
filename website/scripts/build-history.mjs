import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {regenerateLegacy} from './history.mjs';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
console.log(JSON.stringify({historyHtml:regenerateLegacy(root)}));

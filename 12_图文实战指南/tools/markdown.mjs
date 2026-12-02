import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

let marked;
try {
  ({ marked } = await import('marked'));
} catch (error) {
  const bundle = process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES;
  if (!bundle) throw error;
  ({ marked } = await import(pathToFileURL(path.join(bundle, 'marked/lib/marked.esm.js'))));
}
process.stdout.write(marked.parse(fs.readFileSync(0, 'utf8'), { gfm: true }));

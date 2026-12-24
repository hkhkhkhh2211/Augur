#!/usr/bin/env node
// augur npm 包装：只把 Python CLI 提出来；真正的实现仍在 Python。
const { spawnSync } = require('node:child_process');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const map = {
  liuyao:  ['liuyao/engine/scripts/run_liuyao.py'],
  tarot:   ['kit-tools/tarot-draw.py'],
  lenormand:['shared-tools/lenormand-draw.py'],
  liuren:  ['cells/六壬/liuren_public.py'],
  mcp:     ['mcp/divination-mcp.py'],
};
const cmd = process.argv[2];
if (!cmd || !map[cmd]) {
  console.log('usage: augur <' + Object.keys(map).join('|') + '> [args...]');
  process.exit(2);
}
const p = spawnSync('python', [path.join(root, ...map[cmd]), ...process.argv.slice(3)], { stdio: 'inherit' });
process.exit(p.status ?? 1);

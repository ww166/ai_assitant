#!/usr/bin/env node
/**
 * 校验 web/src/lib/terminology.ts 与 packages/v7-shared/src/v7_shared/terminology.py
 * 的术语集合完全一致(单一真相源)。
 *
 * 跑法:node web/scripts/check-terminology.mjs
 * 失败 exit 1(可接入 CI)。
 */
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const root = resolve(__dirname, '..', '..');

const pySrc = readFileSync(resolve(root, 'packages/v7-shared/src/v7_shared/terminology.py'), 'utf-8');
const tsSrc = readFileSync(resolve(__dirname, '../src/lib/terminology.ts'), 'utf-8');

function extractIds(pySrc, pattern) {
  const m = pySrc.match(pattern);
  if (!m) return [];
  // 提取 tuple 的内容
  return m[1].split(',').map(s => s.trim()).filter(Boolean);
}

function extractTsArray(tsSrc, name) {
  const m = tsSrc.match(new RegExp(`export const ${name} = \\[([\\s\\S]*?)\\]`));
  if (!m) throw new Error(`Could not find ${name} in TS`);
  // 提取 id 字段
  const ids = [];
  for (const line of m[1].split('\n')) {
    const idMatch = line.match(/id:\s*['"]([^'"]+)['"]/);
    if (idMatch) ids.push(idMatch[1]);
  }
  return ids;
}

const checks = [
  {
    name: 'CORE_DOMAINS',
    pyGetIds: () => {
      const m = pySrc.match(/class CoreDomain\(str, Enum\):[\s\S]+?ALL_DOMAINS/);
      if (!m) return [];
      const block = m[0];
      return [...block.matchAll(/CoreDomain\.(\w+)\s*=\s*"([^"]+)"/g)].map(x => x[2]);
    },
  },
  {
    name: 'INVARIANTS',
    pyGetIds: () => [...pySrc.matchAll(/InvariantId\.(\w+)\s*=\s*"([^"]+)"/g)].map(m => m[2]),
  },
  {
    name: 'HOOK_EVENTS',
    pyGetIds: () => [...pySrc.matchAll(/HookEventId\.(\w+)\s*=\s*"([^"]+)"/g)].map(m => m[2]),
  },
  {
    name: 'MULTIAGENT_PROTOCOLS',
    pyGetIds: () => [...pySrc.matchAll(/MultiAgentProtocolId\.(\w+)\s*=\s*"([^"]+)"/g)].map(m => m[2]),
  },
  {
    name: 'MEMORY_LAYERS',
    pyGetIds: () => [...pySrc.matchAll(/MemoryLayerId\.(L\d)\s*=\s*"(L\d)"/g)].map(m => m[2]),
  },
  {
    name: 'CONSTRAINT_EDGES',
    pyGetIds: () => [...pySrc.matchAll(/ConstraintEdgeRelation\.(\w+)\s*=\s*"([^"]+)"/g)].map(m => m[2]),
  },
  {
    name: 'KERNEL_PHASES',
    pyGetIds: () => [...pySrc.matchAll(/KernelPhase\.(\w+)\s*=\s*"([^"]+)"/g)].map(m => m[2]),
  },
];

let ok = true;
for (const { name, pyGetIds } of checks) {
  const pyIds = pyGetIds();
  let tsIds;
  try {
    tsIds = extractTsArray(tsSrc, name);
  } catch (e) {
    console.error(`❌ ${name}: ${e.message}`);
    ok = false;
    continue;
  }
  const pySet = new Set(pyIds);
  const tsSet = new Set(tsIds);
  const onlyPy = [...pySet].filter(x => !tsSet.has(x));
  const onlyTs = [...tsSet].filter(x => !pySet.has(x));
  if (onlyPy.length === 0 && onlyTs.length === 0 && pyIds.length === tsIds.length) {
    console.log(`✅ ${name}: ${tsIds.length} items match (${tsIds.join(', ')})`);
  } else {
    ok = false;
    console.log(`❌ ${name}: MISMATCH`);
    console.log(`   Python (${pyIds.length}): ${pyIds.join(', ')}`);
    console.log(`   TS      (${tsIds.length}): ${tsIds.join(', ')}`);
    if (onlyPy.length) console.log(`   only in Python: ${onlyPy.join(', ')}`);
    if (onlyTs.length) console.log(`   only in TS:     ${onlyTs.join(', ')}`);
  }
}

process.exit(ok ? 0 : 1);

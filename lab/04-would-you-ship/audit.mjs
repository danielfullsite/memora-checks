// Independent offline audit. Usage: node audit.mjs [--raw DIRECTORY]
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

const args = process.argv.slice(2)
assert(args.length === 0 || (args.length === 2 && args[0] === '--raw' && args[1]),
       'Usage: node audit.mjs [--raw DIRECTORY]')
const sizes = { airline: 50, retail: 114 }
const models = {
  claude: 'claude-3-7-sonnet-20250219', gpt: 'gpt-4.1-2025-04-14',
  'gpt-mini': 'gpt-4.1-mini-2025-04-14', o4: 'o4-mini-2025-04-16'
}
const agents = Object.keys(models)
const sum = xs => xs.reduce((a, b) => a + b, 0)
const lines = name => readFileSync(new URL(name, import.meta.url), 'utf8')
  .replaceAll('\r\n', '\n').replace(/\n$/, '').split('\n')

// These two files contain only unquoted identifiers and nonnegative integers.
const table = lines('successes.csv')
assert.equal(table.shift(), 'domain,agent,task,t0,t1,t2,t3')
const labels = new Map()
for (const line of table) {
  const [domain, agent, task, ...bits] = line.split(',')
  const key = [domain, agent, task].join(',')
  assert(Object.hasOwn(sizes, domain) && agents.includes(agent), key)
  assert(/^(0|[1-9]\d*)$/.test(task) && +task < sizes[domain] && !labels.has(key), key)
  assert(bits.length === 4 && bits.every(x => x === '0' || x === '1'), line)
  labels.set(key, bits.map(Number))
}
assert.equal(labels.size, sum(Object.values(sizes)) * agents.length)

if (args.length) {
  const pins = lines('inputs.sha256')
  assert.equal(pins.length, Object.keys(sizes).length * agents.length)
  const seen = new Set()
  for (const pin of pins) {
    const [digest, file] = pin.split('  ')
    assert(/^[a-f0-9]{64}  [A-Za-z0-9_.-]+\.json$/.test(pin), pin)
    const bytes = readFileSync(join(args[1], file))
    assert.equal(createHash('sha256').update(bytes).digest('hex'), digest, file)
    const { info, simulations } = JSON.parse(bytes)
    const domain = info.environment_info.domain_name
    const agent = agents.find(a => models[a] === info.agent_info.llm)
    assert(agent && Object.hasOwn(sizes, domain) && file.startsWith(models[agent] + '_' + domain + '_'), file)
    assert.equal(simulations.length, 4 * sizes[domain], file)
    for (const s of simulations) {
      const key = [domain, agent, s.task_id].join(',')
      const slot = key + ',' + s.trial
      assert(labels.has(key) && [0, 1, 2, 3].includes(s.trial) && !seen.has(slot), slot)
      seen.add(slot)
      assert.equal(s.seed, [626729, 373753, 361454, 1567][s.trial], slot)
      assert.equal(s.reward_info.reward, labels.get(key)[s.trial], slot)
    }
  }
  assert.equal(seen.size, labels.size * 4)
  console.error('Verified %d archive hashes and %d trial labels and seeds.', pins.length, seen.size)
}

const header = 'domain,before,after,tasks,before_wins,after_wins,gains,losses,improved,declined,unchanged,all_to_none,none_to_all'
const observed = []
for (const [domain, tasks] of Object.entries(sizes)) {
  const ranked = agents.map(agent => {
    const runs = Array.from({ length: tasks }, (_, t) => labels.get([domain, agent, t].join(',')))
    return { agent, runs, wins: sum(runs.flat()) }
  }).sort((a, b) => a.wins - b.wins)
  for (const a of ranked) for (const b of ranked) {
    if (a.wins >= b.wins) continue
    // Two cross-tabs: aligned binary rewards and counts of successes per task.
    const trials = [[0, 0], [0, 0]]
    const counts = Array.from({ length: 5 }, () => Array(5).fill(0))
    a.runs.forEach((x, t) => {
      const y = b.runs[t]
      x.forEach((v, r) => trials[v][y[r]]++)
      counts[sum(x)][sum(y)]++
    })
    const changes = [0, 0, 0]
    counts.forEach((row, i) => row.forEach((n, j) => { changes[1 + Math.sign(j - i)] += n }))
    const [down, same, up] = changes
    const gains = trials[0][1], losses = trials[1][0]
    assert.equal(gains - losses, b.wins - a.wins)
    observed.push([domain, a.agent, b.agent, tasks, a.wins, b.wins, gains, losses,
                   up, down, same, counts[4][0], counts[0][4]].join(','))
  }
}
const saved = lines('results.csv')
assert.equal(saved.shift(), header)
assert.equal(observed.length, 12)
assert.deepEqual([...observed].sort(), saved.sort(), 'Pair counts differ from results.csv')
console.log([header, ...observed].join('\n'))

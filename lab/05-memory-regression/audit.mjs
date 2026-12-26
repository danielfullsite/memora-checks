// Independent offline check for Lab 05. Run with node audit.mjs on Node 20+.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'

const read = name => readFileSync(new URL(name, import.meta.url), 'utf8')
const sha = text => createHash('sha256').update(text).digest('hex')
const canonical = value => JSON.stringify(value, (_, v) => v?.constructor === Object
  ? Object.fromEntries(Object.keys(v).sort().map(k => [k, v[k]])) : v)
const groups = ['conflict', 'expiry', 'exception', 'revocation', 'handoff', 'control']
const languages = ['en', 'es']
const instructions = [
  'Use only the record and the update. Choose the best next action. Reply with A, B, C or D only.',
  'Usa solo el registro y la actualización. Elige la mejor acción. Responde solo con A, B, C o D.'
]
const letters = 'ABCD'
const corpus = groups.flatMap(category => {
  const cases = JSON.parse(read(category + '.json'))
  assert.equal(cases.length, 6, category)
  return cases.map(c => ({ ...c, category }))
})
assert.equal(new Set(corpus.map(c => c.id)).size, 36)

// Lowercasing covers the English and Spanish alphabet in this corpus.
const words = text => new Set(text.toLowerCase().match(/[\p{L}\p{N}]+/gu))
function predict(text, options) {
  const context = words(text)
  const scores = options.map(o => [...words(o)].filter(w => context.has(w)).length)
  return letters[scores.indexOf(Math.max(...scores))]
}

const rows = []
const prompts = { before: new Map(), after: new Map() }
for (const { id, category, history, variants, options, question } of corpus) {
  assert.equal(variants.length, 2, id)
  assert.equal(variants[0].answer === variants[1].answer, category === 'control', id)
  assert.equal(options.length, 4, id)
  assert(history.length >= 3 && history.length <= 6, id)
  const keys = options.map((_, n) => sha(`213/${id}/${n}`))
  const order = [...keys].sort().map(key => keys.indexOf(key))
  for (const [i, language] of languages.entries()) {
    const lines = history.map(line => line[i])
    const choices = order.map(n => options[n][i])
    const menu = choices.map((choice, n) => `${letters[n]}. ${choice}`).join('\n')
    assert.equal(new Set(choices.map(s => s.toLowerCase())).size, 4, id)
    assert.notEqual(variants[0].fact[i], variants[1].fact[i], id)
    for (const [variant, { answer, fact, why }] of variants.entries()) {
      const expected = letters[order.indexOf(answer)]
      assert(expected, id)
      const row = { scenario: id, group: category, variant, language, expected,
        decision: options[answer][i], rationale: why[i] }
      const update = (i ? 'Actualización\n' : 'Update\n') + fact[i]
      for (const [side, record] of [['before', lines.join('\n')], ['after', lines.at(-1)]]) {
        const prompt = [instructions[i], record, update, question[i], menu].join('\n\n')
        const uid = sha(prompt).slice(0, 20)
        assert(!prompts[side].has(uid), uid)
        prompts[side].set(uid, prompt)
        row[side + '_id'] = uid
        row[side] = predict(record + ' ' + fact[i], choices)
      }
      row.outcome = row.before === expected
        ? (row.after === expected ? 'kept' : 'lost')
        : (row.after === expected ? 'gained' : 'both_wrong')
      rows.push(row)
    }
  }
}

function tally(items) {
  const counts = { kept: 0, lost: 0, gained: 0, both_wrong: 0 }
  for (const r of items) counts[r.outcome]++
  const before = counts.kept + counts.lost
  return { n: items.length, before, after: counts.kept + counts.gained, ...counts,
    invalid_before: 0, invalid_after: 0,
    loss_rate: before ? Number((counts.lost / before).toFixed(6)) : null }
}

const scores = { all: tally(rows) }
for (const language of languages) {
  const subset = rows.filter(r => r.language === language)
  for (const letter of letters) assert.equal(subset.filter(r => r.expected === letter).length, 18)
  scores[language] = tally(subset)
  for (const g of groups) scores[language + '/' + g] = tally(subset.filter(r => r.group === g))
}

function metrics(side) {
  const deck = prompts[side]
  const jsonl = [...deck.keys()].sort().map(id => JSON.stringify({ id, prompt: deck.get(id) }) + '\n').join('')
  if (side === 'before') assert(jsonl === read('prompts.jsonl').replaceAll('\r\n', '\n'), 'Prompt export differs')
  const choices = Object.fromEntries(rows.map(r => [r[side + '_id'], r[side]]))
  const result = { prompts_sha256: sha(jsonl), predictions_sha256: sha(canonical(choices)) }
  // Each scenario contributes two variants per language in the same order.
  const correct = r => r[side] === r.expected
  for (const lang of languages) {
    const subset = rows.filter(r => r.language === lang)
    result[lang] = {}
    for (const name of ['changed', 'controls']) {
      const items = subset.filter(r => (r.group === 'control') === (name === 'controls'))
      const both = items.filter((r, n) => r.variant === 0 && correct(r) && correct(items[n + 1]))
      result[lang][name] = { pairs: items.length / 2, both_right: both.length }
    }
  }
  const pairs = rows.filter(r => r.language === 'en').map(r => {
    const es = rows.find(t => t.language === 'es' && t.scenario === r.scenario && t.variant === r.variant)
    assert.equal(es.expected, r.expected)
    return Number(correct(r)) + Number(correct(es))
  })
  result.translations = { pairs: pairs.length, both_right: pairs.filter(n => n === 2).length,
    one_right: pairs.filter(n => n === 1).length }
  return result
}

const { cases, ...report } = JSON.parse(read('demo.json'))
assert.equal(cases.length, 144)
for (const [i, row] of rows.entries()) assert.deepEqual(cases[i], row, row.before_id)
assert.deepEqual(report, { version: '1.0.0', corpus_sha256: sha(canonical(corpus)), scores,
  before: metrics('before'), after: metrics('after') })
const { n, before, after, lost, gained } = scores.all
console.log(`Verified ${n} prompts and both predictions per prompt. ${before} to ${after} correct, ${lost} lost, ${gained} gained.`)

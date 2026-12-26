// Synthetic fixtures only. Run with node --test test_trial.mjs.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
import { spawnSync } from 'node:child_process'

const read = name => readFileSync(new URL(name, import.meta.url), 'utf8')
const createTrial = runInNewContext(read('trial.js') + '\ncreateTrial')
const deck = JSON.parse(read('runner.html').match(/<script id="data"[^>]*>([\s\S]*?)<\/script>/)[1])
const first = deck.tasks[0]
const copy = x => JSON.parse(JSON.stringify(x))
const get = (trial, i) => trial.steps(first.id)[i]
const fill = (trial, i, value) => trial.set(get(trial, i).key, value)
const omit = (trial, i) => trial.skip(get(trial, i).key)

test('steps require both inputs and forward only the literal note', () => {
  const t = createTrial(deck)
  assert.deepEqual(copy(t.summary().steps),
    {total:144, done:0, ready:72, waiting:72, blocked:0, skipped:0})
  assert.equal(t.steps(first.id).length, 12)
  assert.equal(get(t,0).prompt,first.start)
  assert.equal(get(t,4).prompt,first.full)
  assert.equal(get(t,6).app,'ChatGPT')
  assert.equal(get(t,6).sender,'Claude')
  assert.equal(get(t,6).prompt,null)
  assert.throws(() => fill(t,6,'42'))
  assert.throws(() => omit(t,6))
  const note = 'Private fixture $& {{NOTE}} <tag> 🐝'
  fill(t,0,'  WRONG|' + note + '\n')
  assert.equal(get(t,6).status,'waiting')
  fill(t,4,first.answer)
  assert.equal(get(t,6).status,'ready')
  assert.equal(get(t,6).prompt,first.finish.split('{{NOTE}}').join(note))
  fill(t,6,' UNKNOWN ')
  assert.equal(get(t,6).status,'done')
  assert.equal(t.records()[0].received,'UNKNOWN')
  const s = t.summary()
  assert.equal(s.routes[0].observed.lost,1)
  assert.equal(s.routes[0].checkpoint_errors,1)
  assert.equal(s.routes[0].after_correct_checkpoint.n,0)
  assert.equal(s.routes[0].observed.unknown_received,1)
  assert.equal(s.provenance,'SELF REPORTED')
  assert.equal(JSON.stringify(s).includes('Private fixture'),false)
  assert.throws(() => fill(t,0,'X|retry'))
  assert.throws(() => omit(t,4))
  assert.throws(() => fill(t,6,'retry'))
})

test('reply limits use Unicode code points and invalid inputs never change state', () => {
  const t = createTrial(deck)
  for (const input of [null,{},42,'','A','A|','A|x|y','a|x','A| x','A|x\ny',
                       'A|a\u00a0b','A|\u200b','A|\ud800','A|'+'🟡'.repeat(161)]) {
    assert.throws(() => fill(t,0,input))
  }
  for (const input of [null,[],false,'\t','\udfff','A'.repeat(501)]) {
    assert.throws(() => fill(t,4,input))
  }
  assert.throws(() => t.set('private', 'sensitive'),e => !/private|sensitive/.test(e.message))
  assert.equal(t.summary().steps.done,0)
  fill(t,0,'A|' + '🟡'.repeat(160))
  fill(t,4,'é'.repeat(500))
  fill(t,6,'UNKNOWN')
  assert.equal(t.summary().routes[0].observed.loss_rate,null)
  assert.equal(t.records().length,1)
})

test('skipped prerequisites block exactly their dependents, without double counting', () => {
  const t = createTrial(deck)
  omit(t,0)
  assert.equal(t.summary().steps.blocked,2)
  omit(t,4)
  assert.equal(t.summary().steps.blocked,3)
  assert.equal(get(t,6).status,'blocked')
  assert.throws(() => fill(t,6,'x'))
  assert.throws(() => omit(t,6))
  assert.throws(() => fill(t,0,'A|x'))
  assert.deepEqual(copy(createTrial(deck,copy(t.save())).summary()),copy(t.summary()))
  for (const task of deck.tasks) {
    for (const {key} of t.steps(task.id)) {
      if (t.steps(task.id).find(s => s.key === key).status === 'ready') t.skip(key)
    }
  }
  const s = t.summary()
  assert.equal(s.complete,false)
  assert.equal(s.finished,true)
  assert.equal(s.recorded,0)
  assert.equal(s.steps.blocked,72)
  assert.equal(s.steps.skipped,72)
  for (const r of s.routes) {
    assert.equal(r.observed.invalid,12)
    assert.equal(r.observed.missing,0)
    assert.equal(r.observed.loss_rate,null)
  }
})

test('restoration checks shapes, dependencies, canonical text and redundant saved records', () => {
  const t = createTrial(deck)
  fill(t,0,'X|Fixture')
  fill(t,4,'Test')
  fill(t,6,'Example')
  const saved = copy(t.save())
  const key = i => get(t,i).key
  const restored = createTrial(deck,copy(saved))
  assert.deepEqual(copy(restored.records()),copy(t.records()))
  for (const mutate of [
    s => s.extra = true,
    s => s.version = 'other',
    s => s.schema = '1',
    s => s.responses.other = 'x',
    s => s.responses[key(7)] = null,
    s => s.responses[key(0)] = 'X|Edited',
    s => s.responses[key(4)] = null,
    s => s.responses[key(1)] = ' X|untrimmed',
    s => s.records[0].other = true,
    s => s.records[0].received = 'Altered',
    s => s.records.pop(),
    s => s.records.push(s.records[0]),
    s => delete s.responses[key(4)]
  ]) {
    const modified = copy(saved)
    mutate(modified)
    assert.throws(() => createTrial(deck,modified))
  }
  const edited = t.save()
  edited.records[0].received = 'changed'
  edited.responses[key(0)] = 'X|Changed'
  assert.deepEqual(copy(t.save()),saved)
})

test('all directions and both languages match the Python scorer, including incomplete panels', () => {
  const t = createTrial(deck)
  for (const [i,task] of deck.tasks.entries()) {
    for (const {key,kind} of t.steps(task.id)) {
      const value = kind === 'start' ? (i%5 ? task.checkpoint : 'X') + '|sample' :
                    kind === 'full' ? (i%4<2 ? task.answer : 'UNKNOWN') :
                    (i%2===0 ? task.answer : 'EXTRA')
      t.set(key,value)
    }
  }
  const s = t.summary()
  assert.equal(s.recorded,72)
  assert.equal(s.finished,true)
  assert.equal(s.complete,true)
  assert.equal(s.steps.done,144)
  assert.deepEqual(copy(createTrial(deck,copy(t.save())).summary()),copy(s))
  for (const r of s.routes) {
    for (const k of ['kept','lost','gained','both_wrong']) assert.equal(r.observed[k],3)
    assert.equal(r.observed.loss_rate,0.5)
    assert.equal(r.checkpoint_errors,3)
    assert.equal(r.by_language.en.n,6)
    assert.equal(r.by_language.es.n,6)
  }
  const part = createTrial(deck)
  fill(part,0,'X|note')
  fill(part,4,'UNKNOWN')
  fill(part,6,first.answer)
  fill(part,5,'test')
  omit(part,7)
  assert.equal(part.summary().routes[1].observed.invalid,1)
  assert.equal(part.summary().routes[1].observed.missing,11)
  const script = `
import handoff as h, json, sys
payload = json.load(sys.stdin)
assert payload['deck'] == h.dataset()
for sample in payload['samples']:
    # Exercise the actual scorer with in-memory files.
    class File:
        def __init__(self, row):
            self.data = json.dumps(row)
            self.st_size = len(self.data)
        def stat(self):
            return self
        def read_text(self, encoding):
            return self.data
    result = h.compare([File(row) for row in sample['records']])
    summary = sample['summary']
    assert result['recorded'] == summary['recorded']
    for actual, expect in zip(summary['routes'], result['routes']):
        for key in ('sender', 'recipient', 'checkpoint_errors'):
            assert actual[key] == expect[key]
        groups = [(actual[k], expect[k]) for k in ('observed', 'after_correct_checkpoint')]
        groups += [(actual['by_language'][k], expect['by_language'][k]) for k in ('en', 'es')]
        for got, want in groups:
            assert got['n'] + got['missing'] + got['invalid'] == got['expected']
            assert all(got[k] == v for k,v in want.items())
`
  const samples = [t,part].map(trial => ({records: trial.records(), summary: trial.summary()}))
  const result = spawnSync('python3',['-B','-c',script],{cwd:new URL('.',import.meta.url),
    input:JSON.stringify({deck,samples}), encoding:'utf8'})
  assert.equal(result.status,0,result.stderr)
})

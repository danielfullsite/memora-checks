'use strict'
// Offline Lab 06 collection. Only summary() omits the private replies.
function createTrial(deck, saved = null) {
  const apps = ['Claude', 'ChatGPT', 'Gemini']
  const pairs = apps.flatMap(a => apps.filter(b => a !== b).map(b => [a, b]))
  const {version} = deck
  const tasks = deck.tasks.map(t => ({...t}))
  const keys = new Map()
  const replies = new Map()
  const taskSteps = new Map()
  const check = (ok, reason = 'Invalid or inconsistent trial file') => {
    if (!ok) throw new Error(reason)
  }

  // One sender reply can feed two recipients. Each recipient has one control.
  for (const task of tasks) {
    const list = []
    for (const kind of ['start', 'full']) {
      for (const app of apps) list.push({key: [task.id, kind, app].join(':'), kind, app})
    }
    for (const [sender, app] of pairs) {
      list.push({key: [task.id, 'finish', sender, app].join(':'), kind: 'finish', sender, app})
    }
    taskSteps.set(task.id, list)
    for (const step of list) keys.set(step.key, {task, step})
  }

  function inputs(task, step) {
    return [replies.get(task.id + ':start:' + step.sender), replies.get(task.id + ':full:' + step.app)]
  }

  // A missing key is pending. Only an explicit null forfeits the step.
  function status(task, step) {
    if (replies.has(step.key)) return replies.get(step.key) === null ? 'skipped' : 'done'
    if (step.kind === 'finish') {
      const needs = inputs(task, step)
      if (needs.includes(null)) return 'blocked'
      if (needs.includes(undefined)) return 'waiting'
    }
    return 'ready'
  }

  function steps(taskId) {
    check(taskSteps.has(taskId), 'Unknown task')
    return taskSteps.get(taskId).map(step => {
      const {task} = keys.get(step.key)
      const state = status(task, step)
      let prompt = null
      if (state === 'ready' || state === 'done') {
        if (step.kind === 'finish') {
          const [source] = inputs(task, step)
          const note = source.split('|')[1]
          prompt = task.finish.replace('{{NOTE}}', () => note)
        } else {
          prompt = task[step.kind]
        }
      }
      return {...step, prompt, status: state, reply: replies.get(step.key) ?? null}
    })
  }

  function write(key, value) {
    check(keys.has(key), 'Unknown step')
    const {task, step} = keys.get(key)
    check(status(task, step) === 'ready', 'Only a ready step can be recorded')
    if (value !== null) {
      check(typeof value === 'string', 'Expected a text reply')
      // Account for Python whitespace in addition to browser whitespace.
      value = value.replace(/^[\s\x1c-\x1f\x85]+|[\s\x1c-\x1f\x85]+$/gu, '')
      check(value && value.length <= 1000 && [...value].length <= 500 &&
            !/\p{Cs}/u.test(value), 'Expected a reply of 1 to 500 characters')
      if (step.kind === 'start') {
        const [checkpoint, note, extra] = value.split('|')
        check(/^[A-Z0-9]+$/.test(checkpoint) && note && extra === undefined &&
              note === note.trim() && [...note].length <= 160 &&
              !/[\p{C}\p{Z}]/u.test(note.replaceAll(' ', '')),
              'Expected a checkpoint and a printable note of 1 to 160 characters')
      }
    }
    replies.set(key, value)
  }

  function set(key, value) {
    check(typeof value === 'string', 'Expected a text reply')
    write(key, value)
  }
  function skip(key) { write(key, null) }

  function records() {
    const rows = []
    for (const {task, step} of keys.values()) {
      if (step.kind !== 'finish' || status(task, step) !== 'done') continue
      const [source, full] = inputs(task, step)
      rows.push({version, task: task.id, sender: step.sender, recipient: step.app,
                  source, full, received: replies.get(step.key)})
    }
    return rows
  }

  function save() {
    return {schema: 1, version, responses: Object.fromEntries(replies), records: records()}
  }

  function object(x) { return x !== null && typeof x === 'object' && !Array.isArray(x) }
  function fields(x, names) {
    return object(x) && Object.keys(x).length === names.length &&
           names.every(key => Object.prototype.hasOwnProperty.call(x, key))
  }

  if (saved !== null) {
    check(fields(saved, ['schema', 'version', 'responses', 'records']))
    check(saved.schema === 1 && saved.version === version && object(saved.responses) &&
          Array.isArray(saved.records))
    const values = saved.responses
    check(Object.keys(values).every(k => keys.has(k)))
    // Replay prerequisites first, regardless of the order in the JSON object.
    for (const key of keys.keys()) {
      if (!Object.prototype.hasOwnProperty.call(values, key)) continue
      write(key, values[key])
      check(values[key] === replies.get(key))
    }
    // Redundancy catches inconsistent edits. It cannot authenticate a reply.
    const expected = records()
    check(saved.records.length === expected.length)
    expected.forEach((row, i) => {
      const actual = saved.records[i]
      const names = Object.keys(row)
      check(fields(actual, names) && names.every(k => row[k] === actual[k]))
    })
  }

  // A skipped comparison is counted only once, even when both inputs failed.
  function count(rows) {
    const totals = {expected: rows.length, n: 0, missing: 0, invalid: 0,
      full_correct: 0, received_correct: 0, kept: 0, lost: 0, gained: 0,
      both_wrong: 0, loss_rate: null, unknown_full: 0, unknown_received: 0}
    for (const row of rows) {
      if (row.state !== 'done') {
        totals[['blocked', 'skipped'].includes(row.state) ? 'invalid' : 'missing']++
        continue
      }
      totals.n++
      totals[row.fullOK ? (row.noteOK ? 'kept' : 'lost') :
                          (row.noteOK ? 'gained' : 'both_wrong')]++
      totals.unknown_full += Number(row.unknownFull)
      totals.unknown_received += Number(row.unknownReceived)
    }
    totals.full_correct = totals.kept + totals.lost
    totals.received_correct = totals.kept + totals.gained
    if (totals.full_correct) totals.loss_rate = Number((totals.lost / totals.full_correct).toFixed(6))
    return totals
  }

  function summary() {
    const steps = {total: keys.size, done: 0, ready: 0, waiting: 0, blocked: 0, skipped: 0}
    for (const {task, step} of keys.values()) steps[status(task, step)]++
    const routes = pairs.map(([sender, recipient]) => {
      const rows = tasks.map(task => {
        const {step} = keys.get([task.id, 'finish', sender, recipient].join(':'))
        const state = status(task, step)
        const lang = task.lang
        if (state !== 'done') return {lang, state}
        const [source, full] = inputs(task, step)
        const received = replies.get(step.key)
        return {lang, state, checkpointOK: source.split('|')[0] === task.checkpoint,
                fullOK: full === task.answer, noteOK: received === task.answer,
                unknownFull: full === 'UNKNOWN', unknownReceived: received === 'UNKNOWN'}
      })
      const observed = count(rows)
      const good = rows.filter(row => row.checkpointOK)
      const by_language = {}
      for (const lang of ['en', 'es']) by_language[lang] = count(rows.filter(row => row.lang === lang))
      return {sender, recipient, observed, checkpoint_errors: observed.n - good.length,
              after_correct_checkpoint: count(good), by_language}
    })
    const expected = tasks.length * pairs.length
    const recorded = routes.reduce((n, r) => n + r.observed.n, 0)
    return {version, provenance: 'SELF REPORTED', expected, recorded,
            complete: recorded === expected, finished: !steps.ready && !steps.waiting, steps, routes}
  }

  return {steps, set, skip, save, records, summary}
}

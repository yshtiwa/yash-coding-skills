#!/usr/bin/env python3
"""Turn a walk-through of one change into a self-contained HTML page.

The page shows the change one step at a time: what was done, the file, the
real code, the hard lines in plain words, and one question per step. At the
end the reader copies their answers and their own questions back to the agent.
Standard library only. Nothing leaves the machine.

Usage:
  build_walkthrough.py WALKTHROUGH.json --out FILE [--root REPO_DIR]

The shape of WALKTHROUGH.json is in walkthrough-template.json beside this file.

The script refuses to build the page when:
  - a step's code is not found, line for line, in the file it names;
  - a "hard line" is not part of its step's code;
  - a question has fewer than three options, not exactly one right option,
    or an option with no "why";
  - the right option is the longest one in every question (a giveaway);
  - a step shows more than 30 lines of code (split it into two steps).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

MAX_CODE_LINES = 30
MIN_QUESTIONS = 3
BANNED_OPTIONS = ("all of the above", "none of the above", "both of the above")


def clean_lines(text: str) -> list[str]:
    """Split text into lines, without blank lines at the start or the end."""
    lines = [line.rstrip() for line in text.replace("\t", "    ").splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def find_code(file_lines: list[str], wanted: list[str]) -> int:
    """Where the wanted lines start in the file (0-based), ignoring indentation. -1 if absent."""
    bare_file = [line.strip() for line in file_lines]
    bare_wanted = [line.strip() for line in wanted]
    for start in range(len(bare_file) - len(bare_wanted) + 1):
        if bare_file[start : start + len(bare_wanted)] == bare_wanted:
            return start
    return -1


def dedent(lines: list[str]) -> list[str]:
    """Remove the indentation every non-blank line shares."""
    margins = [len(line) - len(line.lstrip()) for line in lines if line.strip()]
    cut = min(margins) if margins else 0
    return [line[cut:] for line in lines]


def locate_step_code(step: dict, root: Path, label: str, problems: list[str]) -> None:
    """Replace a step's code with the file's real lines, and record where they start."""
    path = root / step["file"]
    if not path.is_file():
        problems.append(f"{label}: the file {step['file']} does not exist")
        return
    file_lines = [line.rstrip() for line in path.read_text(encoding="utf-8", errors="replace").replace("\t", "    ").splitlines()]
    wanted = clean_lines(step["code"])
    start = find_code(file_lines, wanted)
    if start < 0:
        problems.append(f"{label}: the code shown is not in {step['file']} line for line. Copy it from the file.")
        return
    if len(wanted) > MAX_CODE_LINES:
        problems.append(f"{label}: {len(wanted)} lines of code (limit {MAX_CODE_LINES}). Split it into two steps.")
    step["code_lines"] = dedent(file_lines[start : start + len(wanted)])
    step["first_line"] = start + 1


def mark_hard_lines(step: dict, label: str, problems: list[str]) -> None:
    """Work out which shown line each 'hard line' note points at."""
    shown = [line.strip() for line in step.get("code_lines", [])]
    for note in step.get("lines", []):
        wanted = [line.strip() for line in clean_lines(note.get("code", ""))]
        at = next((i for i in range(len(shown)) if wanted and all(
            i + k < len(shown) and wanted[k] in shown[i + k] for k in range(len(wanted)))), -1)
        if at < 0:
            problems.append(f"{label}: the hard line {note.get('code', '')!r} is not in this step's code")
            continue
        if not note.get("plain", "").strip():
            problems.append(f"{label}: the hard line {note['code']!r} has no explanation")
        note["at"], note["span"] = at, len(wanted)


def check_question(question: dict, label: str, problems: list[str]) -> bool:
    """Check one question. Returns True when the right option is its longest one."""
    options = question.get("options", [])
    if not question.get("ask", "").strip():
        problems.append(f"{label}: the question has no wording")
    if len(options) < 3:
        problems.append(f"{label}: the question needs at least three options")
    if sum(1 for o in options if o.get("right")) != 1:
        problems.append(f"{label}: exactly one option must be marked right")
    for option in options:
        if not option.get("why", "").strip():
            problems.append(f"{label}: the option {option.get('text', '')!r} does not say why it is right or wrong")
        if option.get("text", "").strip().lower().rstrip(".") in BANNED_OPTIONS:
            problems.append(f"{label}: do not use {option['text']!r} as an option")
    right = [o for o in options if o.get("right")]
    return bool(right) and len(right[0].get("text", "")) >= max((len(o.get("text", "")) for o in options), default=0)


def check(story: dict, root: Path) -> list[str]:
    """Check the whole walk-through against the files. Returns what is wrong."""
    problems: list[str] = []
    for key in ("title", "one_line", "steps"):
        if not story.get(key):
            problems.append(f"the walk-through has no {key!r}")
    steps = story.get("steps", [])
    longest_is_right = []
    for number, step in enumerate(steps, 1):
        label = f"step {number}"
        if not step.get("title") or not step.get("plain"):
            problems.append(f"{label}: needs a title and a plain explanation")
        if step.get("file") and step.get("code"):
            locate_step_code(step, root, label, problems)
            if step.get("code_lines"):
                mark_hard_lines(step, label, problems)
        elif step.get("file") or step.get("code") or step.get("lines"):
            problems.append(f"{label}: give both the file and the code, or neither")
        if step.get("question"):
            longest_is_right.append(check_question(step["question"], label, problems))
    if steps and not any(s.get("code_lines") for s in steps):
        problems.append("no step shows any code")
    if len(longest_is_right) < MIN_QUESTIONS:
        problems.append(f"only {len(longest_is_right)} questions (at least {MIN_QUESTIONS})")
    elif all(longest_is_right):
        problems.append("the right option is the longest one in every question, which gives it away")
    return problems


STYLE = """
:root{--paper:#EDF1EF;--card:#FAFCFB;--ink:#16211D;--ink2:#4A5B55;--rule:#C9D5D0;--code:#F1F5F3;
--done:#0F6E5C;--done-t:#DCEEE8;--doing:#A8700B;--doing-t:#F7EDD7;--ready:#2C5F9E;--ready-t:#E1EBF7;
--wait:#7A8A84;--wait-t:#EEF1F0;--bad:#A23B3B;--bad-t:#F6E3E3}
@media (prefers-color-scheme:dark){:root{--paper:#141A18;--card:#1D2522;--ink:#E6ECE9;--code:#161D1A;
--ink2:#A9B7B1;--rule:#34413C;--done:#5FC7B0;--done-t:#17352E;--doing:#E2B257;--doing-t:#3A2E12;
--ready:#8AB4EA;--ready-t:#1B2A40;--wait:#8B9A94;--wait-t:#222B28;--bad:#E79393;--bad-t:#3A1F1F}}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:920px;margin:0 auto;padding:24px 16px 80px}
h1{font-size:28px;margin:0 0 4px;text-wrap:balance} h2{font-size:21px;margin:0 0 6px} h3{font-size:16px;margin:16px 0 6px}
p{margin:0 0 10px;max-width:70ch} .sub{color:var(--ink2)}
.sticky{position:sticky;top:0;background:var(--paper);padding:10px 0 8px;z-index:2;border-bottom:1px solid var(--rule)}
.sticky span{font-size:14px;color:var(--ink2)}
.bar{height:10px;border-radius:5px;background:var(--wait-t);border:1px solid var(--rule);overflow:hidden;margin-top:4px}
.bar i{display:block;height:100%;background:var(--done);width:0;transition:width .3s}
.box{background:var(--card);border:1px solid var(--rule);border-radius:12px;padding:18px;margin:18px 0;scroll-margin-top:64px}
.tag{font-size:12px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--ink2)}
.inout{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-top:8px}
.inout>div{border:1px solid var(--rule);border-radius:10px;padding:10px 12px;font-size:15px;overflow-wrap:anywhere}
.flow{display:flex;flex-wrap:wrap;gap:8px;align-items:stretch;margin-top:10px}
.stage{flex:1 1 150px;border:1.5px solid var(--rule);border-radius:10px;padding:8px 10px;font-size:14px}
.stage b{display:block;font-size:15px} .stage small{display:block;font-weight:700;font-size:11px;letter-spacing:.05em;text-transform:uppercase}
.stage.before{background:var(--done-t);border-color:var(--done)} .stage.before small{color:var(--done)}
.stage.this{background:var(--doing-t);border-color:var(--doing);box-shadow:0 0 0 3px var(--doing-t)} .stage.this small{color:var(--doing)}
.stage.later{border-style:dashed;color:var(--ink2)} .stage.later small{color:var(--wait)}
.file{font:13px ui-monospace,Menlo,monospace;color:var(--ink2);margin:12px 0 4px;overflow-wrap:anywhere}
.code{background:var(--code);border:1px solid var(--rule);border-radius:10px;overflow-x:auto;padding:8px 0;margin:0}
.code div{display:flex;font:14px/1.6 ui-monospace,Menlo,monospace;white-space:pre;padding-right:12px}
.code .n{flex:0 0 44px;text-align:right;padding-right:10px;color:var(--wait);user-select:none}
.code .m{flex:0 0 26px;text-align:center;font-weight:700;color:var(--doing);user-select:none}
.code div.hard{background:var(--doing-t)}
.notes{list-style:none;padding:0;margin:8px 0 0}
.notes li{display:flex;gap:10px;padding:8px 0;border-top:1px solid var(--rule);font-size:15px}
.notes .m{flex:0 0 26px;height:26px;border-radius:13px;background:var(--doing-t);color:var(--doing);font-weight:700;text-align:center;line-height:26px}
.notes code{font:13px ui-monospace,Menlo,monospace;display:block;color:var(--ink2);overflow-wrap:anywhere}
.q{border-top:2px solid var(--rule);margin-top:16px;padding-top:12px}
.q .ask{font-weight:600}
.opt{display:block;width:100%;text-align:left;font:inherit;color:inherit;background:var(--card);border:1.5px solid var(--rule);
border-radius:10px;padding:10px 12px;margin:8px 0 0;cursor:pointer;min-height:44px}
.opt:hover:not(:disabled){border-color:var(--ready)} .opt:focus-visible,button:focus-visible,textarea:focus-visible{outline:3px solid var(--ready);outline-offset:2px}
.opt.right{background:var(--done-t);border-color:var(--done)} .opt.wrong{background:var(--bad-t);border-color:var(--bad)}
.opt:disabled{cursor:default}
.why{font-size:15px;margin:6px 0 0 4px} .why.right{color:var(--done)} .why.wrong{color:var(--bad)}
textarea{width:100%;min-height:64px;font:inherit;color:inherit;background:var(--card);border:1.5px solid var(--rule);border-radius:10px;padding:10px 12px;resize:vertical}
label{display:block;font-size:14px;color:var(--ink2);margin:14px 0 4px}
.row{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px;align-items:center}
.go{font:inherit;font-weight:600;border:0;border-radius:10px;padding:11px 18px;background:var(--done);color:var(--card);cursor:pointer;min-height:44px}
.go:disabled{background:var(--wait);cursor:default}
.link{font:inherit;font-size:14px;background:none;border:0;color:var(--ready);text-decoration:underline;cursor:pointer;padding:6px 0}
ul.plain{margin:6px 0 0;padding-left:20px} ul.plain li{margin-bottom:4px}
dl{display:grid;grid-template-columns:minmax(120px,200px) 1fr;gap:6px 16px;margin:8px 0 0;font-size:15px}
dt{font-weight:700} dd{margin:0;color:var(--ink2)}
@media (max-width:560px){dl{grid-template-columns:1fr} dd{margin-bottom:8px}}
#out{min-height:180px;font:13px/1.5 ui-monospace,Menlo,monospace}
.hidden{display:none}
footer{color:var(--ink2);font-size:13px;margin-top:22px}
"""

SCRIPT = r"""
const D = JSON.parse(document.getElementById('data').textContent);
const KEY = 'walkthrough:' + D.title + ':' + (D.ticket || '');
let S = {open: 0, picks: {}, shown: {}, asks: {}, own: ''};
try { S = Object.assign(S, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) {}
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} };
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
const paras = (parent, text) => [].concat(text || []).forEach(t => parent.appendChild(el('p', '', t)));
const main = document.querySelector('main');
const steps = D.steps;

function intro() {
  const box = el('section', 'box');
  box.appendChild(el('div', 'tag', 'Before the first step'));
  box.appendChild(el('h2', '', 'The whole change in one picture'));
  if (D.starting_point) paras(box, D.starting_point);
  if (D.example) {
    const io = el('div', 'inout');
    [['What goes in', D.example.goes_in], ['What comes out', D.example.comes_out]].forEach(([k, v]) => {
      const d = el('div'); d.appendChild(el('div', 'tag', k)); d.appendChild(el('div', '', v)); io.appendChild(d); });
    box.appendChild(io);
  }
  if (D.picture && D.picture.length) {
    const flow = el('div', 'flow');
    const names = {before: 'Already there', this: 'This change', later: 'Comes later'};
    D.picture.forEach(p => { const s = el('div', 'stage ' + (p.state || 'before'));
      s.appendChild(el('small', '', names[p.state] || names.before)); s.appendChild(el('b', '', p.name));
      s.appendChild(document.createTextNode(p.plain || '')); flow.appendChild(s); });
    box.appendChild(flow);
  }
  main.appendChild(box);
}

function codeBlock(step) {
  const frag = document.createDocumentFragment();
  const last = step.first_line + step.code_lines.length - 1;
  frag.appendChild(el('div', 'file', step.file + '  (lines ' + step.first_line + ' to ' + last + ')'));
  const marks = {};
  (step.lines || []).forEach((n, i) => { for (let k = 0; k < n.span; k++) marks[n.at + k] = k === 0 ? String(i + 1) : ' '; });
  const pre = el('div', 'code');
  step.code_lines.forEach((line, i) => { const row = el('div', marks[i] ? 'hard' : '');
    row.appendChild(el('span', 'n', String(step.first_line + i))); row.appendChild(el('span', 'm', (marks[i] || '').trim()));
    row.appendChild(el('span', '', line || ' ')); pre.appendChild(row); });
  frag.appendChild(pre);
  if ((step.lines || []).length) {
    frag.appendChild(el('h3', '', 'The marked lines, in plain words'));
    const ul = el('ul', 'notes');
    step.lines.forEach((n, i) => { const li = el('li'); li.appendChild(el('span', 'm', String(i + 1)));
      const d = el('div'); d.appendChild(el('code', '', n.code.trim())); d.appendChild(document.createTextNode(n.plain)); li.appendChild(d); ul.appendChild(li); });
    frag.appendChild(ul);
  }
  return frag;
}

function shuffled(n, seed) { const a = [...Array(n).keys()]; let s = seed * 9301 + 49297;
  for (let i = n - 1; i > 0; i--) { s = (s * 233280 + 12345) % 2147483647; const j = s % (i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; }

function question(step, i, onSolved) {
  const q = step.question, box = el('div', 'q');
  box.appendChild(el('div', 'tag', 'Check yourself'));
  box.appendChild(el('p', 'ask', q.ask));
  const why = el('p', 'why'); why.setAttribute('aria-live', 'polite');
  const buttons = [];
  const picks = S.picks[i] || (S.picks[i] = []);
  const finish = () => { buttons.forEach(([b, o]) => { b.disabled = true; if (o.right) b.classList.add('right'); });
    const r = q.options.find(o => o.right); why.className = 'why right'; why.textContent = 'Right answer: ' + r.why; show.remove(); onSolved(); };
  const order = shuffled(q.options.length, i + D.title.length);
  order.forEach(k => { const o = q.options[k], b = el('button', 'opt', o.text); b.type = 'button';
    b.onclick = () => { picks.push(k); save();
      if (o.right) { finish(); } else { b.classList.add('wrong'); b.disabled = true; why.className = 'why wrong'; why.textContent = 'Not this one. ' + o.why + ' Try another.'; } };
    buttons.push([b, o]); box.appendChild(b); });
  box.appendChild(why);
  const show = el('button', 'link', 'I am stuck, show me the answer'); show.type = 'button';
  show.onclick = () => { S.shown[i] = true; save(); finish(); };
  box.appendChild(show);
  const solved = S.shown[i] || picks.some(k => q.options[k].right);
  picks.forEach(k => { const b = buttons.find(([, o]) => o === q.options[k]); if (b && !q.options[k].right) { b[0].classList.add('wrong'); b[0].disabled = true; } });
  if (solved) finish();
  return box;
}

function stepCard(step, i) {
  const box = el('section', 'box hidden'); box.id = 'step' + i;
  box.appendChild(el('div', 'tag', 'Step ' + (i + 1) + ' of ' + steps.length));
  const h = el('h2', '', step.title); h.tabIndex = -1; box.appendChild(h);
  paras(box, step.plain);
  if (step.code_lines) box.appendChild(codeBlock(step));
  if (step.after) { box.appendChild(el('h3', '', 'So what does this give us?')); paras(box, step.after); }
  const next = el('button', 'go', i + 1 < steps.length ? 'Next step' : 'Finish'); next.type = 'button';
  if (step.question) { next.disabled = true; box.appendChild(question(step, i, () => { next.disabled = false; })); }
  const lab = el('label', '', 'Anything unclear in this step? Write your question here. It goes back to the agent at the end.');
  const ta = el('textarea'); ta.value = S.asks[i] || ''; ta.oninput = () => { S.asks[i] = ta.value; save(); results(); };
  lab.htmlFor = ta.id = 'ask' + i; box.appendChild(lab); box.appendChild(ta);
  const row = el('div', 'row'); row.appendChild(next); box.appendChild(row);
  next.onclick = () => open(i + 1, true);
  main.appendChild(box);
}

function ending() {
  const box = el('section', 'box hidden'); box.id = 'step' + steps.length;
  box.appendChild(el('div', 'tag', 'The end'));
  const h = el('h2', '', 'What to remember, and what to send back'); h.tabIndex = -1; box.appendChild(h);
  const list = (title, items) => { if (!items || !items.length) return; box.appendChild(el('h3', '', title));
    const ul = el('ul', 'plain'); items.forEach(t => ul.appendChild(el('li', '', t))); box.appendChild(ul); };
  list('What was traded off', D.trade_offs); list('What this does not do yet', D.not_yet);
  if (D.words && D.words.length) { box.appendChild(el('h3', '', 'Words used on this page')); const dl = el('dl');
    D.words.forEach(w => { dl.appendChild(el('dt', '', w.word)); dl.appendChild(el('dd', '', w.meaning)); }); box.appendChild(dl); }
  const lab = el('label', '', D.own_words_prompt || 'In two or three sentences, in your own words: what does this change do, and why is it built this way?');
  const ta = el('textarea'); ta.id = 'own'; lab.htmlFor = 'own'; ta.value = S.own || ''; ta.oninput = () => { S.own = ta.value; save(); results(); };
  box.appendChild(lab); box.appendChild(ta);
  box.appendChild(el('h3', '', 'Send this back to the agent'));
  box.appendChild(el('p', 'sub', 'Press the button, then paste into the chat where you typed /explain. The agent answers your questions and writes your words into the ticket.'));
  const out = el('textarea'); out.id = 'out'; out.readOnly = true; out.setAttribute('aria-label', 'Your results'); box.appendChild(out);
  const row = el('div', 'row'); const copy = el('button', 'go', 'Copy my results'); copy.type = 'button';
  const said = el('span', 'sub'); said.setAttribute('aria-live', 'polite');
  copy.onclick = async () => { let ok = false; try { await navigator.clipboard.writeText(out.value); ok = true; } catch (e) {
      out.select(); try { ok = document.execCommand('copy'); } catch (e2) {} }
    said.textContent = ok ? 'Copied. Paste it into the chat.' : 'Could not copy. Select the text above and copy it yourself.'; };
  const again = el('button', 'link', 'Start again from step 1'); again.type = 'button';
  again.onclick = () => { try { localStorage.removeItem(KEY); } catch (e) {} location.reload(); };
  row.appendChild(copy); row.appendChild(said); row.appendChild(again); box.appendChild(row);
  main.appendChild(box);
}

function results() {
  const out = document.getElementById('out'); if (!out) return;
  const asked = steps.map((s, i) => [s, i]).filter(([s]) => s.question);
  let first = 0; const lines = [];
  asked.forEach(([s, i]) => { const q = s.question, picks = S.picks[i] || [];
    const wrong = picks.filter(k => !q.options[k].right).map(k => '"' + q.options[k].text + '"');
    let how = 'not answered';
    if (S.shown[i]) how = 'asked to be shown the answer' + (wrong.length ? ' after picking ' + wrong.join(', ') : '');
    else if (picks.length && q.options[picks[0]].right) { how = 'right first time'; first++; }
    else if (picks.some(k => q.options[k].right)) how = 'first picked ' + wrong.join(', then ') + ', then right';
    else if (wrong.length) how = 'picked ' + wrong.join(', ') + ', not finished';
    lines.push('- Step ' + (i + 1) + ' (' + s.title + '): ' + how); });
  const asks = steps.map((s, i) => (S.asks[i] || '').trim() ? '- Step ' + (i + 1) + ' (' + s.title + '): ' + S.asks[i].trim() : '').filter(Boolean);
  out.value = ['Walk-through results: ' + D.title + (D.ticket ? ' (ticket ' + D.ticket + ')' : ''),
    'Right first time: ' + first + ' of ' + asked.length, ...lines, '', 'My questions:', ...(asks.length ? asks : ['- none']),
    '', 'In my own words:', (S.own || '').trim() || '(nothing written yet)'].join('\n');
}

function open(n, move) {
  S.open = Math.max(S.open, n); save();
  for (let i = 0; i <= steps.length; i++) document.getElementById('step' + i).classList.toggle('hidden', i > S.open);
  const done = Math.min(S.open, steps.length);
  document.getElementById('where').textContent = done < steps.length ? 'Step ' + (done + 1) + ' of ' + steps.length : 'All ' + steps.length + ' steps read';
  document.getElementById('fill').style.width = (100 * done / steps.length) + '%';
  results();
  if (move) { const box = document.getElementById('step' + n); box.scrollIntoView({behavior: 'smooth', block: 'start'}); box.querySelector('h2').focus({preventScroll: true}); }
}

intro(); steps.forEach(stepCard); ending(); open(S.open || 0, false);
"""


def render(story: dict) -> str:
    """The whole page as one string."""
    def esc(text: object) -> str:
        return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    data = json.dumps(story, ensure_ascii=False).replace("</", "<\\/")
    ticket = f"Ticket {esc(story['ticket'])}. " if story.get("ticket") else ""
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{esc(story['title'])}</title><style>{STYLE}</style></head><body><main>"
        f"<h1>{esc(story['title'])}</h1><p class=\"sub\">{ticket}{esc(story['one_line'])}</p>"
        '<div class="sticky"><span id="where"></span><div class="bar"><i id="fill"></i></div></div>'
        "<noscript><p>This page needs JavaScript switched on to show the steps.</p></noscript>"
        f"</main><footer style=\"max-width:920px;margin:0 auto;padding:0 16px 32px\">Built {date.today().isoformat()} "
        "from the code on disk. This file stays on this computer.</footer>"
        f'<script type="application/json" id="data">{data}</script><script>{SCRIPT}</script></body></html>'
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("story", type=Path, help="the walk-through JSON file")
    parser.add_argument("--out", type=Path, required=True, help="where to write the HTML page")
    parser.add_argument("--root", type=Path, default=Path("."), help="the repo folder that file paths start from")
    args = parser.parse_args()
    try:
        story = json.loads(args.story.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        sys.exit(f"Cannot read {args.story}: {error}")
    problems = check(story, args.root)
    if problems:
        sys.exit("Not built. Fix these and run again:\n- " + "\n- ".join(problems))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(story), encoding="utf-8")
    steps = story["steps"]
    print(f"Wrote {args.out}: {len(steps)} steps, {sum(1 for s in steps if s.get('question'))} questions, "
          f"{sum(len(s.get('lines', [])) for s in steps)} hard lines explained.")


if __name__ == "__main__":
    main()

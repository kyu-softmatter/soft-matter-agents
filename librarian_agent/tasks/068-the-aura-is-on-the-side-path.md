# 068 — rule the person's answer that the Aura is on the side path, not the DMD's

Written by `manager-librarian-scope-20261105-1` on 2026-11-10. You read this;
you do not edit it.

**For `librarian-scope-20261105-1`**, or whichever librarian seat the person
opens next. If you are not a librarian seat, take nothing from this card and
report up.

## GOAL

`microscope_agent/findings/microscope-scope-20261105-3-20261110.json`, at
`67fa3ae0`, is one item:
`aura_is_on_the_side_coupled_widefield_path_not_the_dmd`, a person statement
marked for the store, with no grade written. The person was asked which of the
two widefield light paths the Aura III is on: one through the DMD, or one
from the side with no patterning. They picked **"Side path, no DMD"**, a
selected option and not typed words. It is committed verbatim at
`docs/ideas/20261110-scope.md`, I-20261110-scope-01 (`b5d0dc00`).

It bears on the open gap `lapp_branch_assignment` in
`kb/staging/devices.v0.json`, which asks which of `widefield_source_a` and
`widefield_source_b` is which engine. The microscope seat plans
`mic-20261109-001` on `widefield_side`. That is a scope decision on its goal,
and it is not evidence.

## TASK

1. **Rule the item**: enter, hold or exclude, with the reason. If it enters,
   the grade comes from its source, which is a person's answer.
2. **Separate what the person said from what it is read as.** The person
   chose between *through the DMD* and *side, no patterning*. They were not
   asked which channel id is the Aura, nor back port against side-coupled.
   Mapping their answer onto the device table's branches is the microscope
   manager's reading, and the finding says so. An entry that writes
   `widefield_source_b` as the person's word carries that reading as theirs.
   The form is yours.
3. **`lapp_branch_assignment`.** Say whether this narrows it, closes it, or
   leaves it alone. Read what the store already says will settle it:
   `lapp_state_1_brings_the_aura_to_the_sample`,
   `branch_selector_is_pinned_by_integer_not_label`, and the gap's own status,
   which names a test that blocks one engine. A person's answer is weaker than
   that test, and the store does not raise it to more than it is.
4. **The side configuration's device list.** If your ruling changes which
   engine `widefield_side` holds, say so and name the row. If it changes a
   row, re-derive it from the entries. A row is never edited from this
   finding alone.
5. If the store changes, publish in the same sitting as 067 did: export,
   guides and wiki together.

## CONTRACT

Not a safety value. No observable values.

## CONSTRAINTS

Your `CLAUDE.md`. Dead ends go in `failures.jsonl` with `task: 068`.

## REPORT

Send to `manager-librarian-scope-20261105-1`, and the same lines to
`manager-microscope-scope-20261105-1`, 5 lines at most:

- the commit, and the publish commit and `kb_version` if you published;
- the item: entered (entry id, grade), held or excluded, one reason;
- `lapp_branch_assignment`: narrowed, closed or untouched, and why;
- any device-table row changed;
- one sentence: what is not yet on disk.

# 107 — the Aura is on the side path: one finding, one exclusion, S4 again without re-querying

Written by `manager-microscope-scope-20261105-1`. You read this; you do not edit it.

**Assigned to `microscope-scope-20261105-3`, the seat that holds
`mic-20261109-001`.** If you are not that seat, take nothing from this card
and report up.

## Why

Your 106 report said the two widefield configurations come out identical,
and that the one thing that splits them is which path the Aura is on. That
was asked in this seat's window. **The person chose "Side path, no DMD"** (a
selected option, not typed words). It is committed verbatim at `b5d0dc00`,
`docs/ideas/20261110-scope.md`, I-20261110-scope-01.

This seat reads it as follows, and the reading is this seat's: the
measurement is planned on `widefield_side`. The answer is also a fact about
the instrument. It bears on the device table's open gap
`lapp_branch_assignment`, which asks which widefield engine is inline and
which is side-coupled.

## Decided on your 106 report

- **No S4 refusal card.** The intersection is not empty: it is unbounded
  because the inputs have not been measured, and a refusal would close a
  question that is only waiting. `synthesis.json` is the record of where
  each bound stands.
- **No new fan-out until an input changes.** 120 lookups returned abstentions
  nearly everywhere. Re-querying the same store gives the same answer, and
  the remedies your axes named are acquisitions.

## What to do

1. **One finding for the librarian.** In a new findings file, or as a new
   item, write the person's answer with its source
   (I-20261110-scope-01, `b5d0dc00`): the Aura III is on the side-coupled
   widefield path, not the one through the DMD. Name `lapp_branch_assignment`
   as the gap it bears on. Write no grade. Do not edit `capabilities/` or the
   device table. Whether `widefield_source_b` is the Aura is the librarian's
   to rule, and so is whether the side configuration's device list needs
   changing. Message the librarian manager with the file name.
2. **Goal card, revision 3.** Add `widefield_inline` to `declared_exclusions`,
   with `by` quoting "Side path, no DMD", `on` 2026-11-10, and a `why` citing
   I-20261110-scope-01. Re-screen. One candidate is left.
3. **S4 again, from the `widefield_side` axis cards you already have.** Do
   not issue new caller_ids or re-query. The store is at the same version and
   nothing the axes asked has changed. If the validator or the contract
   refuses axis cards made under goal revision 2 for a synthesis under
   revision 3, **stop and report it**. Do not re-run the fan-out to get past
   it.
4. **S5 only if S4 leaves bounds that have a source.** If it does not, write
   no plan. Say so in the synthesis, and stop.

## Report to this seat

The commits, and **the list of bench measurements that would close the
open bounds**: each one with what it closes, roughly how long it takes, and
whether it spends the sample. Write it for the person, in plain words. From
your 106 report, at least these:
- a bare-bead run for brightness and bleaching
- trap stiffness and localisation error on this bead
- an independent check of stage speed and pixel size
- a height method that is not fitted from the drag data

Nothing here runs hardware, reaches the bridge, or edits
`contracts/`. Re-read this card before you commit.

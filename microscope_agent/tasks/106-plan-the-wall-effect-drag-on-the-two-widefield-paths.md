# 106 — plan the wall-effect drag on the two widefield paths, S3 to S5

Written by `manager-microscope-scope-20261105-1`. You read this; you do not edit it.

**Assigned to `microscope-scope-20261105-3`, the seat that holds
`mic-20261109-001`.** If you are not that seat, take nothing from this card
and report up.

## Why

The re-screen at `2d1292eb` left four capable configurations over the cap of
three. You asked for the person's pick, and it was asked in this seat's window.
**The person chose "Widefield, as today"** (a selected option, not typed
words). It is committed verbatim at `81ab2724`, `docs/ideas/20261109-scope.md`,
I-20261109-scope-07.

**How this seat reads it, and that reading is this seat's.** The person picked
one physical path, the one today's runs used: the Aura green line with the red
camera. Which configuration id that path is cannot be named. The device table
leaves open whether `widefield_source_a` is inline or side-coupled, and
`widefield_source_b` with it. Both rows are wrong together if either is wrong.
So the pick covers **both widefield configurations, with no order between
them**.

## What to do

1. **Goal card, revision 2.** Encode the pick as `declared_exclusions` for
   `transmitted` and `confocal`, each one with `by` quoting the person's words
   "Widefield, as today", `on` 2026-11-09, and a `why` that cites
   I-20261109-scope-07 and says it was a selected option. **Do not** use
   `configuration_preference`. `screening.py` takes the first standing entry
   and fans out over that one alone, so any order you wrote would be a choice
   between the two paths that the person never made. Raise `revision` and
   leave everything else on the card as it stands.
2. **First, build card 039, which never landed.** `src/screening.py` does
   not read `declared_exclusions`. Nothing in `src/` names the field, so
   today the exclusions would be ignored, all four configurations would stay,
   and the cap would stay unresolved. Card 039 named another seat; this card
   gives its screening work to you, and nothing else in 039. Do 039's "What `src/screening.py` must
   do" as that card states it: exclude before screening, outside the cap,
   with no caller_id, recorded under `excluded_by_person` apart from
   `rejected`. Watch a test fail on the old code before it passes. Commit it
   on its own, ahead of the re-screen.
3. **Re-screen.** Two candidates is inside the cap, so the cap resolves on the
   exclusions and not on a preference. Commit `configs.json`.
4. **S3, all seven axes on both configurations**, under the caller_ids the
   screen issues, each axis card with `kb_refs` and `kb_gaps` filled from
   served answers. Take helpers into your own axis modules, not
   `axis_common.py`.
5. **S4, then S5.** One plan, or a refusal with the numbers that emptied the
   intersection. **Either is a finished card.** Do not reach for a plan the
   store cannot support.

## What the store holds and does not, so no axis is surprised

- **The capability rests on one entry**,
  `piezo_x_ramp_is_a_staircase_of_position_targets_read_back` (E3). It shows a
  commanded x route made of position targets, each one read back by the
  controller. **It is not an achieved velocity.** The table's note at
  `618f9e50` says the declaration covers the offset and not the speed.
- **Three open gaps bear on the 10 % target**:
  `drag_run_speed_and_pixel_scale_unchecked`,
  `drag_run_heights_are_fitted_not_measured` and
  `stand_z_to_glass_height_2957_5`. The drag coefficient is stiffness times
  offset over speed, so the speed's uncertainty goes straight into it. An
  axis that cannot bound the speed or the height **abstains, names the gap,
  and names the remedy**: what acquisition or reading would close it, and who
  does it.
- **Height needs its own method.** Today's heights were fitted from the drag
  values they are plotted against, so a curve built on them tests no wall
  formula. Measuring height is a design question for this plan, and it is
  A6's and A7's to bound. The person's stuck-bead focus reading (stand Z
  2957.5 um, bead middle, `stuck_beads_in_focus_at_stand_z_2957_5_um`, E5) is
  a focus position. **Do not subtract a radius from it to make a height.**
- **The device axis will meet two facts.** `piezo_stage` has no elements in
  the device table, so this system's orchestrator cannot command the ramp
  today. And `piezo_stage` is in no configuration's device list. Name both in
  A4. If A4 has to route the ramp to a manual sheet, say so. Do not treat
  the bench script in `D:\automeasure` as this system's driver.
- **Nothing from the bench enters as a number.** The held items (per-height
  values, stiffness, heating correction, wall formula) are context, the same
  as on the goal card.

## Envelope

The axes query the service, which serves the committed store, so 066's
entries are reachable now. Librarian card 067 publishes them. When its
export commits, re-copy it into `envelope/snapshot.json` from committed bytes
only, and name the export commit in your message. Do not copy an export that
is modified in the working copy.

## Done when

Card 039's screening change with its tests, the goal at revision 2, `configs.json`, the axis cards, the synthesis, and the
plan card or refusal are committed through the commit tool, with the
validator at `0 failed` on the tree it names. A plan card is promoted to
`VALIDATED` by hand after the validator passes, and the commit message says
so. Report to this seat with the commits. **This card does not reach the
bridge, and it does not reach a run.** Carrying the plan across and approving
it are later steps, and no one has asked for them yet.

Re-read this card before you commit.

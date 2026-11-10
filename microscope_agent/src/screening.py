"""S3.0: keep only the configurations that can actually produce the observable.

Deterministic Python, no model (4.5). The screen reads contracts/ and nothing
else: no device table, no run history, and deliberately **no lessons** -- a
lesson may reorder candidates but may never remove one, and the surest way to
break that is to let screening see them (P16, 8.2).

Three things leave here: the surviving candidates, the kb_version pinned for
the whole fan-out, and one caller_id per (candidate, axis). The ids are issued
here because a sub-agent that chose its own could impersonate a sibling's, and
text found in a document could make it do so (4.3.1 rule 3).

This file knows no devices and imports none (7.2 rule 2). It has to run with no
instrument attached, or planning would need hardware to happen.

Reading contracts/ and nothing else is a statement about inputs. The entry
point at the bottom writes one thing, the stage's own record under
questions/<qid>/ (7.1), because a stage that leaves no trace cannot be audited
and the record is what a person reads when the screen stops.
"""

from __future__ import annotations

import os
import sys

# Running this file as a script puts its own directory at the head of
# sys.path, and this directory holds operator.py. `operator` is a
# standard-library module that `enum` imports during interpreter start-up, so
# the shadow does not wait to be asked for: `import argparse` below is enough
# to pull our operator.py into the middle of the standard library's own
# import and fail there. operator.py says the same thing from the other side
# and resolves it by loading its dependencies by path.
#
# Dropping this directory from sys.path costs nothing here -- this module
# imports no sibling -- and it has to happen before the first import that
# scans the path. sys and os are already loaded by the time any module body
# runs, so importing them does not scan it.
#
# The collision is in a fixed filename, not in this file: plan.md 7 names
# operator.py, and 4.6 already uses the term "system operator". Renaming it to
# system_operator.py would remove the collision for every caller instead of
# each caller working around it, and that rename belongs to the design seat.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or os.curdir) != _HERE]

import argparse                                                  # noqa: E402
import json                                                      # noqa: E402
import re                                                        # noqa: E402
from dataclasses import dataclass, field                         # noqa: E402
from datetime import datetime, timezone                          # noqa: E402
from pathlib import Path                                         # noqa: E402

AGENT = Path(__file__).resolve().parent.parent
REPO = AGENT.parent
CONTRACTS = REPO / "contracts"

AXES = ["a1", "a2", "a3", "a4", "a5", "a6", "a7"]


class ScreeningError(RuntimeError):
    """Raised when the inputs cannot be read. Not the same as a refusal:
    a refusal is an answer, this is the absence of one."""


# --------------------------------------------------------------------------- #
# inputs
# --------------------------------------------------------------------------- #


def load_capabilities(agent: str = "microscope") -> dict:
    return json.loads((CONTRACTS / "capabilities" / f"{agent}.json").read_text())


def load_vocabulary() -> dict[str, dict]:
    doc = json.loads((CONTRACTS / "observables.json").read_text())
    return {entry["id"]: entry for entry in doc.get("observables", [])}


def load_limits() -> dict:
    return json.loads((CONTRACTS / "validation_limits.json").read_text())


def read_kb_version(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text()).get("kb_version")
    except json.JSONDecodeError:
        return None


ENVELOPE_SNAPSHOT = REPO / "microscope_agent" / "envelope" / "snapshot.json"
STORE_INDEX = REPO / "librarian_agent" / "kb" / "index.json"


def pin_kb_version() -> tuple[str | None, str]:
    """Fix the knowledge version for the whole fan-out (4.3.1), from the envelope.

    Siblings reading different KBs are not independent -- the difference is
    itself a channel between them -- and the question stops being reproducible.

    THE PIN COMES FROM THIS AGENT'S ENVELOPE AND NOT FROM THE STORE'S LIVE
    INDEX, and the reason is that the live index can name a version that does
    not exist for anybody else. It is written whenever the librarian edits the
    store, committed or not, so it hashes a working tree. Measured on
    2026-09-20: index.json read kbv-3d0db7d01c4a, the running server reported
    the store at kbv-f13a3eedb47b minutes later, and a kb_query pinned to the
    first was REFUSED -- `a version that was never committed is not servable`.
    Pinning the fan-out there would hand every axis a pin the service cannot
    answer, and 21 cards would come back degraded for a reason none of them
    could name.

    envelope/snapshot.json is the opposite case: a byte copy of a published
    export, carrying the commit it was built from, checked by check 26 against
    the entries as that commit holds them. It is also what 4.3.2 gives an
    executing agent instead of a store of its own.

    The store index stays as a fallback for a tree with no envelope yet, and
    the caller is told which was used, because a pin read off a working tree
    is a different claim from one read off a committed export.
    """
    pinned = read_kb_version(ENVELOPE_SNAPSHOT)
    if pinned:
        return pinned, "envelope"
    return read_kb_version(STORE_INDEX), "store_index"


def librarian_service_available() -> bool:
    """Whether the store was reached through the librarian, or read off disk.

    False, and not by accident: the service is M3 and does not exist (4.3.0),
    so everything this stage knows it read out of the store's own files. That
    is the degraded path as 4.3.2 defines it -- no gap detection, no conflict
    detection, no external search -- and `degraded` means exactly that, we do
    not know what we missed.

    This is the one line to change when the MCP server exists. Until then a
    card claiming otherwise claims a pass that never happened: M1's completion
    condition is one pass with the librarian **on**, with degraded empty (9.1),
    and an empty list written while nothing was asked is that condition
    reported as met.
    """
    return False


def produced_ids(configuration: dict) -> dict[str, list[str]]:
    """Normalise `produces` to {observable_id: [compositions required]}.

    An entry is either a bare id or an object naming what it has to be composed
    with. Optical trapping puts no light on a detector, so an observable that
    needs a trap is produced by the imaging configuration the trap rides on,
    and never by the trap alone.
    """
    out: dict[str, list[str]] = {}
    for entry in configuration.get("produces", []) or []:
        if isinstance(entry, str):
            out[entry] = []
        elif isinstance(entry, dict) and "id" in entry:
            out[entry["id"]] = list(entry.get("requires_composition", []))
        else:
            raise ScreeningError(f"produces entry is neither an id nor an object: {entry!r}")
    return out


# --------------------------------------------------------------------------- #
# candidates
# --------------------------------------------------------------------------- #


@dataclass
class Candidate:
    config: str
    devices: list[str]
    optical_path: str | None
    composed_with: list[str] = field(default_factory=list)
    grounds: str = ""

    def as_dict(self) -> dict:
        return {
            "config": self.config,
            "optical_path": self.optical_path,
            "devices": self.devices,
            "composed_with": self.composed_with,
            "grounds": self.grounds,
        }


@dataclass
class Rejection:
    config: str
    reason: str


@dataclass
class Screening:
    observable: str
    candidates: list[Candidate]
    rejected: list[Rejection]
    kb_version: str | None
    cap: int
    pin_source: str = "store_index"
    cap_unresolved: bool = False
    cap_resolved_by: str | None = None
    preference_honoured: str | None = None
    preference_refused: list[dict] = field(default_factory=list)
    excluded_by_person: list[dict] = field(default_factory=list)
    undiscriminating: list[str] = field(default_factory=list)
    degraded: list[str] = field(default_factory=list)

    @property
    def refused(self) -> bool:
        return not self.candidates


def read_exclusions(goal: dict, by_id: dict[str, dict]) -> list[dict]:
    """The person's `declared_exclusions`, read from THIS goal and nowhere else (card 039).

    An exclusion removes a configuration from scope for this goal. It is the
    person's decision, not a finding about the instrument, so it is kept apart
    from `rejected`, never counts against the cap, and gets no caller_id. A
    later goal inherits none of it: only the goal being screened is read.

    A shape that cannot be read, or an exclusion naming something the
    capability table does not hold, stops the screen the way a malformed
    preference does: a card excluding a configuration that does not exist is a
    card to fix, and quietly ignoring it would send a fan-out down a path the
    person meant to close.
    """
    raw = goal.get("declared_exclusions")
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(x, dict) for x in raw):
        raise ScreeningError(
            f"the goal card's declared_exclusions is {raw!r}; it must be a list of "
            "items with configuration, by, on and why"
        )
    out: list[dict] = []
    seen: set[str] = set()
    for item in raw:
        missing = [k for k in ("configuration", "by", "on", "why") if not item.get(k)]
        if missing:
            raise ScreeningError(f"a declared_exclusions item {item!r} lacks {', '.join(missing)}")
        name = item["configuration"]
        if name not in by_id:
            raise ScreeningError(
                f"declared_exclusions names {name!r}, which is not a configuration in the "
                "capability table; the card is the thing to fix"
            )
        if name in seen:
            continue
        seen.add(name)
        out.append({"config": name, "by": item["by"], "on": item["on"], "why": item["why"]})
    return out


def screen(goal: dict, capabilities: dict | None = None) -> Screening:
    """Which configurations can produce this observable, and at most the cap.

    Screening asks one question -- can this configuration put this quantity on
    a detector -- and refuses to answer any other. Everything about how well it
    would do so belongs to S3, which has not run yet.
    """
    capabilities = capabilities or load_capabilities()
    vocabulary = load_vocabulary()
    limits = load_limits()
    cap = int(limits.get("max_configs_after_screening", 3))

    observable = (goal.get("observable") or {}).get("name", "")
    if not observable:
        raise ScreeningError("the goal card names no observable; S2 did not finish (4.5.1)")

    by_id = {c["config"]: c for c in capabilities.get("configurations", [])}
    candidates: list[Candidate] = []
    rejected: list[Rejection] = []
    excluded = read_exclusions(goal, by_id)
    excluded_ids = {e["config"] for e in excluded}

    if observable not in vocabulary:
        # Populated means absence is a real answer; provisional means the name
        # is simply undecided. Either way the question goes back to S2 rather
        # than being rewritten here -- the designer may not change the question
        # it was given (4.5).
        status = capabilities.get("status")
        reason = ("the vocabulary is fixed and does not define it"
                  if status == "populated" else
                  "the vocabulary is provisional and has not named it yet, which is undecided rather than impossible")
        pinned, pin_source = pin_kb_version()
        return Screening(observable, [], [Rejection("(vocabulary)", reason)], pinned, cap, pin_source,
                         excluded_by_person=excluded)

    for config_id in sorted(by_id):
        if config_id in excluded_ids:
            # Taken out before screening: not screened, not counted against the
            # cap, not rejected (a rejection is a finding about the instrument,
            # and this is the person's decision), and no caller_id follows.
            continue
        configuration = by_id[config_id]
        role = configuration.get("role", "imaging")
        produces = produced_ids(configuration)

        if role == "perturbation":
            rejected.append(Rejection(config_id, "perturbation: it drives the sample and produces no observable of its own"))
            continue
        if observable not in produces:
            rejected.append(Rejection(config_id, f"does not produce {observable!r}"))
            continue

        required = produces[observable]
        missing = []
        for partner_id in required:
            partner = by_id.get(partner_id)
            if partner is None:
                missing.append(f"{partner_id} is not a configuration")
            elif partner.get("role") != "perturbation":
                missing.append(f"{partner_id} is not a perturbation and cannot be composed in")
            elif config_id not in (partner.get("composes_with") or []):
                missing.append(f"{partner_id} does not compose with {config_id}")
        if missing:
            rejected.append(Rejection(config_id, "; ".join(missing)))
            continue

        grounds = f"declares {observable!r}"
        if required:
            grounds += f", composed with {', '.join(required)}"
        candidates.append(Candidate(
            config=config_id,
            devices=list(configuration.get("devices", [])),
            optical_path=configuration.get("optical_path"),
            composed_with=list(required),
            grounds=grounds,
        ))

    pinned, pin_source = pin_kb_version()
    result = Screening(observable, candidates, rejected, pinned, cap, pin_source,
                       excluded_by_person=excluded)
    if pin_source != "envelope" and not librarian_service_available():
        # Keyed on a missing kb_version this said the opposite of the truth: a
        # store that read fine left degraded empty, which is the claim that the
        # librarian answered. A store that cannot be read at all is a different
        # fact and stays visible as a null kb_version.
        #
        # NARROWED 2026-09-20, and narrowed rather than dropped. This stage
        # asks the store nothing: it screens against contracts/ and the one
        # thing it took from outside was the pin. Taken from the envelope, that
        # is this agent's own hash-checked copy of a published export, which
        # 4.3.2 gives an executing agent precisely so it need not read the
        # store -- so nothing was missed and naming the librarian here would
        # report a degraded pass that did not happen. Taken from the store's
        # index, the stage did read the store's files, which is the degraded
        # path as 4.3.2 defines it, and the field still says so.
        result.degraded.append("librarian_agent")
    if len(candidates) > cap:
        apply_cap(result, goal, by_id)
    apply_preference(result, goal, by_id)
    return result


def apply_cap(result: Screening, goal: dict, by_id: dict[str, dict]) -> None:
    """Cut to the cap using the goal's priorities -- or stop and say it cannot.

    4.5.3 caps the fan-out at three configurations and says to cut by the
    goal's priority. The priorities are physical_feasibility, target_accuracy,
    evidence_grade and cost, and **not one of them can be evaluated here**: all
    four need numbers that S3 produces, and S3 is what the cut is deciding
    whether to run. Cutting anyway would mean dropping a candidate on no
    grounds, which is the failure P16 names -- a configuration that is never
    tried never accumulates the record that would have justified trying it.

    So the cap goes unresolved and a person picks, once (4.5.1 branch c). The
    discriminator that would settle this case is not missing knowledge but a
    missing field: which contrast mechanism a configuration needs is written in
    prose in `label`, where deterministic code cannot read it.

    Both halves of that field are contracts/, which this seat reads and does
    not write: `requires_contrast` on each configuration in
    capabilities/microscope.json, and `sample_contrast` on the goal card -- a
    list, because a sample offers a set of mechanisms rather than one. The
    goal card's field is not declared in goal.schema.json yet, so this reads it
    where it will be and stops while it is absent. Reading a field that may not
    exist is not the same as inventing its value (P2).

    On this instrument the field cuts only for a label-free sample. One
    configuration is label_free and three need fluorescence, and a fluorescent
    bead offers both mechanisms, so a fluorescent sample leaves all four
    standing and the cap stays unresolved. That is the correct outcome rather
    than a disappointing one: a cut that appears for the wrong reason is worse
    than no cut.
    """
    sample_contrast = goal.get("sample_contrast")
    if sample_contrast is not None and (
        not isinstance(sample_contrast, list)
        or not all(isinstance(m, str) for m in sample_contrast)
    ):
        # A scalar would still satisfy `in` by substring, so "label_free" would
        # match the string "label_free,fluorescence" and a configuration would
        # survive on spelling. Stopping loudly beats a discriminator that reads
        # as working: a malformed goal card is S2's to fix, and the screen may
        # not repair the question it was given (4.5).
        raise ScreeningError(
            f"the goal card's sample_contrast is {sample_contrast!r}; "
            "it must be a list of contrast mechanisms the sample offers"
        )

    usable: list[str] = []
    for term in goal.get("priority", []) or []:
        if term != "contrast":
            result.undiscriminating.append(term)
            continue

        # Two halves, and either one missing leaves the cap unresolved: which
        # contrast a configuration requires, and which the sample offers.
        declared = all("requires_contrast" in by_id[c.config] for c in result.candidates)
        if not declared or not sample_contrast:
            result.undiscriminating.append(term)
            continue

        # Membership, not equality. A sample offers a set: a fluorescent bead
        # still has refractive contrast, so it satisfies label_free too, and
        # equality against "fluorescence" would drop transmitted -- leaving
        # three, inside the cap, so the cap would read as resolved and the
        # fan-out would go out one candidate short. A configuration removed on
        # a comparison that was never about capability is the failure P16 names
        # arriving as a bug rather than a decision, and in that shape nobody
        # argues with it.
        kept = [c for c in result.candidates
                if by_id[c.config].get("requires_contrast") in sample_contrast]

        # A term counts as usable only if it actually cut the list to within
        # the cap and left something. Saying otherwise was this function's
        # earlier shape and it was worse than stopping: the cap read as
        # resolved, every candidate survived, and to_configs handed fan_out
        # more (candidate, axis) pairs than the ceiling allows -- so the stage
        # raised instead of writing the record a person needs to read. A cut
        # that empties the list is a stop rather than a refusal: a refusal is
        # an answer about the instrument, and this is an answer about one
        # priority term.
        if not kept or len(kept) > result.cap:
            result.undiscriminating.append(term)
            continue

        result.candidates = kept
        usable.append(term)
        result.cap_resolved_by = "discriminator"
    if not usable:
        result.cap_unresolved = True


def apply_preference(result: Screening, goal: dict, by_id: dict[str, dict]) -> None:
    """The person's tie-break, honoured only where there is a tie to break.

    4.5.1 branch (c) resolves an unresolvable cap by asking the person once,
    and the answer rides on the goal card as `configuration_preference`, in
    order. It is a tie-break and not an instruction, so two limits hold.

    It is consulted only while the cap is unresolved. Where a discriminator
    already cut, there is nothing for a preference to settle, and letting it
    speak anyway would let a goal card overrule a decision made on capability.

    A configuration the screen rejected stays rejected. If a preference names
    one of those -- or names nothing in the table at all -- it is not honoured,
    the refusal is recorded with the reason the screen gave, and the cap stays
    unresolved so nothing fans out. Honouring it would let a goal card route
    around the one stage whose whole job is to say what this instrument cannot
    do, which is the difference between a tie-break and an override. The list
    stops at the first entry that cannot be honoured rather than sliding to the
    next: a card that asked for an incapable configuration is a card to fix,
    and quietly granting its second choice would hide that.

    A shape that cannot be read stops loudly, the way a malformed
    sample_contrast does. Content that names something unusable is recorded
    instead, because the field was readable and what it asked for is simply not
    available -- and that distinction is worth a record rather than a traceback.

    What this function does not do is add evidence. A preference raises no
    grade, supports no number, and is not an assumption, because a preference
    has nothing to falsify. S4 may not cite it.
    """
    preference = goal.get("configuration_preference")
    if preference is None:
        return
    if not isinstance(preference, list) or not all(isinstance(x, str) for x in preference):
        raise ScreeningError(
            f"the goal card's configuration_preference is {preference!r}; "
            "it must be an ordered list of configuration ids"
        )
    if not result.cap_unresolved:
        return

    standing = {c.config: c for c in result.candidates}
    for name in preference:
        if name in standing:
            result.candidates = [standing[name]]
            result.cap_unresolved = False
            result.cap_resolved_by = "preference"
            result.preference_honoured = name
            return
        reason = next((r.reason for r in result.rejected if r.config == name), None)
        if reason is None and name in {e["config"] for e in result.excluded_by_person}:
            reason = "the person excluded it for this goal (declared_exclusions); a preference cannot bring it back"
        if reason is None:
            reason = "not a configuration in the capability table"
        result.preference_refused.append({"config": name, "reason": reason})
        return


# --------------------------------------------------------------------------- #
# outputs
# --------------------------------------------------------------------------- #


def caller_id(qid: str, config: str, axis: str, revision: int = 1) -> str:
    """`<qid>:v<N>:<config>:<axis>` -- the form common.schema.json requires.

    The v-less form this emitted until now is accepted only while the cards
    that predate a6dca6a migrate, and is refused after. Card 005 migrated the
    twenty-five ids already written; it did not touch the generator, so the
    old form would have come back on the first fan-out this stage issued.
    Nothing caught it because an unresolved cap empties fan_out, and every
    fan-out since has been unresolved -- a defect that waits for the cap to
    resolve is one a green run does not see.

    The revision is the axis card's, not the goal's, and at issue time it is
    1: the cards these ids name do not exist yet. A later revision re-queries
    under its own v<N>, which is the axis seat's to do -- rewriting an id in
    place would point a card at a caller the query log has no calls for (005).
    """
    return f"{qid}:v{revision}:{config}:{axis}"


def fan_out(result: Screening, qid: str, limits: dict | None = None,
            revision: int = 1) -> list[dict]:
    """One sub-agent per (candidate, axis), with its id issued here."""
    limits = limits or load_limits()
    ceiling = int(limits.get("max_subagents_per_question", 21))
    jobs = [
        {"caller_id": caller_id(qid, c.config, axis, revision), "config": c.config, "axis": axis,
         "kb_version": result.kb_version}
        for c in result.candidates for axis in AXES
    ]
    if len(jobs) > ceiling:
        raise ScreeningError(f"{len(jobs)} sub-agents exceeds the ceiling of {ceiling} (4.5.3)")
    return jobs


def to_configs(result: Screening, goal: dict, qid: str, revision: int = 1) -> dict:
    """questions/<qid>/configs.json -- the audit record of what survived.

    `artifact: "screening"` is what makes the validator read this file at all:
    a json file with neither `card` nor `artifact` is collected and checked
    against nothing, which is how this record spent its first day (P4). The
    schema now holds two invariants that were both defects here first -- an
    empty fan_out whenever the cap is unresolved, and preference_honoured with
    preference_is_not_evidence whenever a preference resolved it.
    """
    return {
        "artifact": "screening",
        "schema_version": "0.1",
        "qid": qid,
        # Which revision of the question this screened. Without it the record is
        # byte-identical across a revision of the goal card, so a later reader
        # cannot tell whether a fan-out reflects the question as it now stands
        # -- the ledger's (card_id, revision, hash) rule, one layer down.
        "goal_id": goal.get("id"),
        "goal_revision": goal.get("revision"),
        "stage": "S3.0",
        "observable": result.observable,
        "kb_version": result.kb_version,
        "cap": result.cap,
        "candidates": [c.as_dict() for c in result.candidates],
        "rejected": [{"config": r.config, "reason": r.reason} for r in result.rejected],
        "cap_unresolved": result.cap_unresolved,
        "cap_resolved_by": result.cap_resolved_by,
        "preference_honoured": result.preference_honoured,
        "preference_refused": result.preference_refused,
        **({"excluded_by_person": result.excluded_by_person} if result.excluded_by_person else {}),
        "priority_terms_not_evaluable_here": result.undiscriminating,
        "fan_out": (fan_out(result, qid, revision=revision)
                    if not result.cap_unresolved and result.candidates else []),
        "degraded": result.degraded,
        "screened_against": ("contracts/capabilities/microscope.json and contracts/observables.json only; "
                             "no lessons (P16). The kb_version above is a pin and not an input to the screen: "
                             f"it was read from {'microscope_agent/envelope/snapshot.json' if result.pin_source == 'envelope' else 'librarian_agent/kb/index.json'}, "
                             f"which is {'a committed published export this agent copied' if result.pin_source == 'envelope' else 'the store working tree and may name a version the service cannot answer'}"),
        **({"preference_is_not_evidence": " ".join(
            ([
                "a human tie-break settles which capable configuration to spend the "
                "fan-out on and justifies nothing in the plan: no grade, no number, "
                "not an assumption, and S4 may not cite it. The reason for this pick "
                "was not given, and none was invented (4.5.1 c)."
            ] if result.preference_honoured else []) +
            ([
                "A declared exclusion is the person's decision about this goal and "
                "says nothing about the excluded configuration's merits: it raises "
                "and lowers no grade, supports no number, and S4 may not cite it. "
                "It is recorded under excluded_by_person and not under rejected."
            ] if result.excluded_by_person else []))}
           if (result.preference_honoured or result.excluded_by_person) else {}),
    }


def to_refusal(result: Screening, goal: dict, qid: str, created_at: str) -> dict:
    """A refusal is a first-class output, and it carries numbers (P5)."""
    reason_code = ("observable_not_producible"
                   if any(r.config == "(vocabulary)" for r in result.rejected)
                   else "no_capable_configuration")
    return {
        "card": "refusal",
        "schema_version": "0.1",
        "id": f"refusal-{qid}-s30",
        "qid": qid,
        "thread": goal.get("thread", f"solo-{qid}"),
        "round": goal.get("round", 0),
        "revision": goal.get("revision", 1),
        "author": "microscope_agent",
        "created_at": created_at,
        "status": "REFUSED",
        "stage": "S3.0",
        "refused_what": f"producing {result.observable!r} on this instrument",
        "reason_code": reason_code,
        "counterexample": [{
            "parameter": "capable_configurations",
            "required_number": "configurations_required",
            "limit_number": "configurations_available",
            "statement": "screening needs at least one configuration that declares this observable, and the capability table declares none",
        }],
        # These two were `computed:` with no formula, and check 17 refused every
        # refusal card this function wrote -- none had ever been written before
        # 2026-11-09, so nothing had run it. Neither is arithmetic: one is a rule
        # of the screen and the other a count read off the capability table, so
        # each is stated as what it is, with the thing that would retire it.
        "numbers": [
            {"name": "configurations_required", "value": 1, "unit": "count",
             "source": "assumed:a_screening_minimum", "grade": "E5"},
            {"name": "configurations_available", "value": len(result.candidates), "unit": "count",
             "source": "assumed:a_capability_table_read", "grade": "E5"},
        ],
        "assumptions": [
            {"rationale_id": "a_screening_minimum",
             "statement": "S3.0 needs at least one configuration that declares the observable; "
                          "with none there is nothing to fan out over (4.5, S3.0).",
             "numbers": ["configurations_required"],
             "falsifier": "a change to 4.5's S3.0 that lets the system designer proceed with no "
                          "configuration"},
            {"rationale_id": "a_capability_table_read",
             "statement": "The count of configurations declaring the observable is read off "
                          "contracts/capabilities/microscope.json by the screen, not measured.",
             "numbers": ["configurations_available"],
             "falsifier": "re-running the screen after the capability table declares the observable"},
        ],
        "kb_refs": [],
        # A refusal at S3.0 asks the librarian nothing: it reads the capability
        # table. A card that never reached the service says so (check 39), and
        # an empty list here would claim an answer nobody gave.
        "degraded": sorted(set(result.degraded) | {"librarian_agent"}),
    }


# --------------------------------------------------------------------------- #
# entry point
# --------------------------------------------------------------------------- #


QID_SHAPE = re.compile(r"^[a-z0-9-]+$")


def qid_of(goal: dict) -> str:
    """The qid names a folder, so it has to be usable as one.

    The validator's path rule expects questions/<qid>/ with the qid in
    [a-z0-9-]+ (8, the repository layout rule). Checking it here means a
    malformed id is refused before a directory is created under it, rather
    than leaving a folder nothing will ever look in.
    """
    qid = goal.get("qid", "")
    if not isinstance(qid, str) or not QID_SHAPE.match(qid):
        raise ScreeningError(
            f"the goal card's qid {qid!r} cannot name a folder: "
            "questions/<qid>/ requires [a-z0-9-]+ (7.1)"
        )
    return qid


def record_path(qid: str, refused: bool) -> Path:
    """Where the stage's record goes.

    A refusal is a card that leaves this agent, so it carries the identifier in
    its filename the way plan_microscope_<qid>.json does (7.1 rule 4).
    configs.json is an internal audit record and the path already says whose
    question it belongs to, so it stays short.
    """
    folder = AGENT / "questions" / qid
    name = f"refusal_microscope_{qid}_s30.json" if refused else "configs.json"
    return folder / name


def main(argv: list[str] | None = None) -> int:
    """Run S3.0 on a goal card and leave its record on disk.

    Nothing ran this stage before this block existed. screen(), to_configs()
    and to_refusal() were reachable only from a Python prompt, so the artifact
    7.1 asks for -- questions/<qid>/configs.json -- was written by nothing, and
    the stage could be exercised only by a throwaway script whose output went
    nowhere. A stage nobody can run from the repository is a stage whose
    behaviour is a claim.

    Exit codes, because a caller has to tell three outcomes apart without
    parsing prose:

      0  a record was written. What happened is in the record: candidates and a
         fan-out, or candidates with cap_unresolved and no fan-out, or a
         refusal card. A screen that stops at the cap exits 0 -- the stop is an
         outcome that got recorded, not a failure to produce one (4.5.1 c).
      2  the inputs could not be read, or the goal card is malformed. This is
         the absence of an answer rather than an answer, which is the line
         ScreeningError draws.
      3  a record for this qid already exists. Records are facts in this
         agent's commit history, so overwriting one silently would rewrite a
         fact; --force says to do it deliberately.
    """
    parser = argparse.ArgumentParser(
        description="S3.0: screen configurations for a goal card and record the result."
    )
    parser.add_argument("goal", type=Path, help="path to the goal card (4.5.1)")
    parser.add_argument("--revision", type=int, default=1,
                        help="the fan-out revision; a re-run at a new pin is a new one (4.5.5), "
                             "and the caller_ids it issues carry it as v<N>. Without this the "
                             "record said v1 while the cards it launched said v2")
    parser.add_argument("--force", action="store_true",
                        help="overwrite an existing record for this qid")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the record and write nothing")
    args = parser.parse_args(argv)

    try:
        goal = json.loads(args.goal.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot read the goal card: {exc}", file=sys.stderr)
        return 2
    if goal.get("card") != "goal":
        print(f"{args.goal} is not a goal card (card={goal.get('card')!r})", file=sys.stderr)
        return 2

    try:
        qid = qid_of(goal)
        result = screen(goal)
    except ScreeningError as exc:
        print(f"S3.0 could not run: {exc}", file=sys.stderr)
        return 2

    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        if result.refused:
            record = to_refusal(result, goal, qid, created_at)
        else:
            record = to_configs(result, goal, qid, args.revision)
    except ScreeningError as exc:
        # to_configs calls fan_out, which refuses to issue more sub-agents than
        # the ceiling allows. That is the absence of a record, not a record.
        print(f"S3.0 produced no record: {exc}", file=sys.stderr)
        return 2
    blob = json.dumps(record, ensure_ascii=False, indent=2) + "\n"

    print(f"S3.0 {result.observable}: {len(result.candidates)} candidates, "
          f"{len(result.rejected)} rejected, cap {result.cap}")
    for c in result.candidates:
        print(f"  candidate {c.config}: {c.grounds}")
    for r in result.rejected:
        print(f"  rejected  {r.config}: {r.reason}")
    if result.cap_unresolved:
        print(f"  cap unresolved: {len(result.candidates)} candidates over a cap of "
              f"{result.cap}, and none of {', '.join(result.undiscriminating)} can be "
              "evaluated at S3.0. No fan-out; a person picks once (4.5.1 c).")
    if result.degraded:
        print(f"  degraded: {', '.join(result.degraded)} -- we do not know what we missed")

    path = record_path(qid, result.refused)
    if args.dry_run:
        print(f"--dry-run: would write {path.relative_to(REPO)}")
        print(blob, end="")
        return 0
    if path.exists() and not args.force:
        print(f"{path.relative_to(REPO)} already exists; --force overwrites it", file=sys.stderr)
        return 3
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(blob)
    print(f"wrote {path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

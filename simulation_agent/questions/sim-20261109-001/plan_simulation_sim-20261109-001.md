# plan-sim-20261109-001: the smoke cell of a drag calibration

*Generated from the JSON beside this file, which is authoritative (P3). Status: VALIDATED.*

One sphere in a harmonic trap of 4 pN/um, fluid at 30 um/s, timestep 4e-05 s, startup 0.1 s discarded, then a record of 0.03 s saved every 0.001 s.

At the conservative per-step cost the run takes 10 s and stores 2e-06 GB.

## Success criteria

- **statistics_met**: the person's target, which is on the UNCERTAINTY: the block standard error of the mean offset, as a fraction of it, at or below 10 per cent. The recovered stiffness is gamma*v over the offset, so its relative error is the offset's
- **recovered_stiffness_within_target**: the recovered stiffness within 10 per cent of the declared one. STRICTER THAN THE TARGET AND DECLARED ANYWAY, because it is what `can the known stiffness be recovered` asks in so many words. At the planned error it is met about three runs in four by chance alone; see open_risks

## Open risks

- THE RECOVERED STIFFNESS IS NOT EVIDENCE ABOUT ANY TRAP. gamma and k_t both go in and the estimator inverts the equation the integrator solved (output_independent_of_input false). A pass tests the integrator and the estimator; what carries information is the error model -- whether the block error agrees with sigma*sqrt(2*tau/T), in which the stiffness has cancelled.
- The two success criteria are not the same test. The target is on the uncertainty, and a cell sized for 10 per cent of uncertainty recovers the stiffness within 10 per cent only about three times in four. A miss on recovered_stiffness_within_target with statistics_met is expected at that rate and is not the method failing; holding the deviation at 95 per cent would need about four times the record.
- ONE CELL OF 9. 3 cells are refused at the conservative cost (S4 refusal card) and the other 5 kept cells wait for this run's measured rate. The sweep as a plan also meets a check that cannot read it: check 40 reads only top-level conditions, so a window that varies across a sweep's points -- which varies_with permits -- has nowhere to stand. Raised to manager-simulation.
- This runs on trap_hoomd_backend, which holds the trap as a harmonic bond to a fixed tether because HOOMD has no harmonic external field, on the CPU build in WSL. It has not been run for this question.
- The trap is harmonic by declaration: no escape and no anharmonicity (A7). This cell's offset is ten thermal widths, about half a micrometre, well inside any real trap's range; the fast row is not.
- The viscosity is E3 and of order one millipascal second, and it cancels out of the recovered over declared ratio because the same gamma imposes and inverts the drag. On the bench it does not cancel, and the sample temperature is neither actuated nor read.

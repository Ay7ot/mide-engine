# Runbook: autonomous runtime

The runtime is opt-in. Merging its code does not start anything. Nothing runs
until `mide runtime install` enables the timer.

## Install

```sh
mide runtime init      # store, directories, default policy
$EDITOR "$MIDE_DATA/runtime/policy.json"   # objectives, caps, repos
mide runtime policy-check
mide runtime install   # writes and starts the systemd user timer
mide runtime status
```

`init` is idempotent and never overwrites an existing policy. `install` refuses
to overwrite unit files it does not own (look for the `# Managed by mide`
header).

## Check

```sh
mide runtime status          # mode, last tick age, jobs, tokens
mide runtime status --json   # the same, for a client
mide runtime report          # write and print today's digest
mide runtime jobs            # recent jobs
mide runtime job <id>        # one job, full row
```

A tick older than 10 minutes while the timer is enabled is a problem, not
silence. Check `systemctl --user list-timers mide-runtime.timer` and
`journalctl --user -u mide-runtime.service -n 50`.

## Brief

`mide runtime brief` prints the one-screen summary the mobile client reads, and
rewrites `~/.mide/runtime/reports/latest-brief.md` on most ticks (a tick that is
locked leaves the previous brief). `mide runtime brief --json` is the same data
for a client.

## Opportunities

Observers run during each tick: git every 2 minutes, GitHub every 15. They
write to the opportunity backlog and the digest. Nothing is executed from an
opportunity yet; this is the propose step.

```sh
mide runtime observe --force
mide runtime dismiss <id>
mide runtime dismiss --repo /home/agent/work/urgadget --kind pr-waiting
```

A dismissed opportunity stays dismissed until the condition changes: a new
commit for `ci-red`, a new PR number, or a different set of dirty paths. A
content-only edit to an already dirty file does not reopen `dirty-tree`. An
open opportunity not seen for six hours is resolved. GitHub observation needs
an `origin` remote on github.com; anything else records an observer error.
`observe` takes the tick lock and runs while paused, because it only reads and
proposes; a crashed observe can delay ticks for up to three minutes. GitHub auth
problems appear as "Observer errors in the last 24h" in the digest.

## Pause and resume

```sh
mide runtime pause    # writes PAUSE, stops running units, requeues them
mide runtime resume   # clears PAUSE
```

Pause is the kill switch. It stops scheduling and stops active units. Nothing
is deleted; queued work resumes on the next tick after `resume`.

## A job is blocked

Blocked means a human decision, not a retry. The digest lists blocked jobs with
their summary.

```sh
mide runtime job <id>          # read error_class and summary
mide runtime jobs --state blocked
```

Common causes: the objective is not active, the level exceeds the grant, the
retry budget is spent, or the unit was abandoned. Fix the cause, then requeue
it:

```sh
mide runtime unblock <id>
```

Unblock resets the attempt counter, so the job gets a fresh retry budget. A
blocked job suppresses new scheduled jobs of the same objective and kind until
it is cleared, which is deliberate: it stops a failing objective from filling
the queue every interval.

## The timer stopped

```sh
systemctl --user status mide-runtime.timer
systemctl --user start mide-runtime.timer
journalctl --user -u mide-runtime.service -n 100
mide runtime status
```

If the user manager restarted (or the box rebooted), `Linger=yes` and
`Persistent=true` bring the timer back and run one catch-up tick. Jobs that were
running are marked abandoned and retried once.

## Recovery from a bad night

```sh
mide runtime pause
mide runtime report
mide runtime jobs --state failed
# inspect artifacts
ls ~/.mide/runtime/artifacts/
```

Artifacts and the transcript path are kept after a failure; worktrees are
removed. Set `MIDE_RUNTIME_KEEP_WORKTREE=1` for a single debugging run if you
need the checkout; the variable is forwarded to the unit, so it applies to
tick-launched jobs.

## Uninstall

```sh
mide runtime uninstall   # stops the timer, removes only managed unit files
```

The store and artifacts stay under `~/.mide/runtime/`. Delete them by hand if
you want a clean slate.

## Limits and expectations

- Two jobs at a time, 45 minutes each, 6 GiB and 1 GiB swap per job.
- No IO cap per job: the user manager does not delegate `io`.
- L0 and L1 only. No code changes, no merges, no deploys.
- The digest is the interface. If it is quiet and an objective is active, treat
  that as a signal.

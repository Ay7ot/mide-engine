# Review pre-flight, test maps and three-viewport visual QA

Date: 2026-12-18
Status: accepted

## Context

Agent loops can produce pull requests of thousands of lines. Google Cloud
Tech's "7 practical ways to review massive agent-generated PRs" (YK Sugi,
17 December 2026) proposes verifying that the change needs to be that large,
then slicing it across layers: automated review, interactive questions, a
`TESTING.md` test map, a visual structure walkthrough, visual QA at phone,
tablet and laptop widths, audio review and a final cleanup pass.

An independent check of the example 11,150-line pull request found that 54% of
it was the same HTML page copied four times. The review tool's own analyser
listed the page once and never flagged the copies. Size alone is not a useful
signal, and review layers do not replace a small change.

Mide already has an independent reviewer with semantic passes, `simplify`, a
testing skill, `agent-browser` and `gstack`. It did not have a deterministic
size and duplicate check before review, a reviewer-facing test map, or a
standard three-viewport visual QA step.

## Decision

1. Add `scripts/review_preflight.py`, a read-only stdlib script. It reports
   effective review lines after lockfiles, generated/vendored trees and
   byte-identical copies are separated, duplicate groups, largest files, review
   load at 200 and 400 lines per sitting and split warnings. It works on a
   committed range (`--base ... --head ...`) or the working tree including
   untracked files, and emits human text or JSON. Committed refs are pinned to
   resolved OIDs for every git call, and staged-deletion recreations are
   compared through git's own diff so EOL and clean/smudge filters follow git.
   Human output escapes control and bidi characters in untrusted paths and refs.
2. Run the pre-flight in `/review` before building the packet. A large-change
   warning goes to the user as a split or rewrite question. Duplicate copies
   are read once but every copy's path and role stays in scope; generated files
   leave the size estimate, not the review when they can change behavior.
3. Add a short `TESTING.md` test map for large or generated changes, in the
   repository when the project keeps it there or as a PR artifact otherwise.
   The map names suites, commands, verified behavior and gaps. It navigates; it
   never records a pass result as proof.
4. Add a three-viewport visual QA step to `testing` for user-visible web
   changes: phone, tablet and desktop, baseline comparison in a separate
   worktree when needed, independent critics when subagents are available, and
   evidence paths for every finding.
5. Do not adopt `repo-walkthrough`, audio review or severity-voting reviewers
   now. `repo-walkthrough` requires Node, ffmpeg, Playwright and an optional
   Gemini key, which cuts against the engine's no-dependency rule; Mide has
   `diagrams` and `pr-artifacts` for structure and evidence. Audio review is
   niche. Multiple reviewer votes cost extra calls and the reviewer's semantic
   passes already exist.

## Alternatives

- Catch duplicates only in the reviewer's head: unreliable and late.
- Vendor `repo-walkthrough` as a bundled skill: adds a Node/ffmpeg/browser
  toolchain and a Gemini dependency to an engine that promises stdlib-only
  Python.
- Make `TESTING.md` the evidence of passing: rejected. The map is navigation;
  raw command output and CI remain the evidence.
- Block merges at a hard line threshold: rejected. The script warns and asks;
  splitting is a human decision that depends on the project and risk.

## Tradeoffs and risks

- Generated and vendored classification is heuristic. Common directory names
  (`build`, `out`, `target`, `dist`, `vendor`, ...) are matched at any depth and
  `--include-generated` overrides exclusion. The output lists what was excluded
  and warns when common directory names matched, so a misclassified source tree
  is visible; pass `--include-generated` to count it.
- Byte-identical duplicate detection does not catch near-duplicates (one line
  different). The report shows largest files so a reviewer still sees a large
  near-copy.
- The pre-flight is triage, not review. Generated, lock and vendored files
  stay in scope when their generator, lock mode or vendored patch changes
  behavior.
- Three-viewport visual QA adds browser work for UI changes; it is required
  only where a user-visible web surface changes, and gaps must be stated.

## Sources

- Google Cloud Tech, "7 practical ways to review massive agent-generated PRs",
  https://x.com/GoogleCloudTech/status/2133604470655180843 (17 Dec 2026)
- Sulat, "Google Cloud Tech's seven ways to review huge agent PRs",
  https://news.sulat.com/2026/12/18/google-agent-pr-review (18 Dec 2026)
- GoogleCloudPlatform/devrel-demos pull request 1567, repo-walkthrough example

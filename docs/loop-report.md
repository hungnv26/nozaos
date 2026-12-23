# Loop report

One entry a week on whether NozaOS's way of improving itself is getting better
(change plan 12g). The newest entry is first. Numbers that cannot be measured yet say
so; a number is never estimated.

What is counted:

| Number | Where it comes from |
| --- | --- |
| Checks on a booted image | lines starting `check "` in `.github/scripts/vm-checks.sh` |
| Unit tests | `tools/lint.sh` |
| Past incidents replayed | entries of `tests/incidents/incidents.json` |
| Assistant score, English and Vietnamese | `tools/assistant-eval.py` (see `docs/assistant-eval.md`) |
| Nights with a nightly run, and clean ones | `output/nightly/<pc>/history.tsv` on the Mac |
| Hours from a failure to a pull request | the agent's runs (`agent.yml`) |
| Share of the agent's pull requests merged unchanged | pull requests from `agent/` branches |
| Defects found by people instead of tests | issues, and the change plan's log |
| Cost of the agent | the key's usage page; the user reads it |

A pull request that changes the loop itself (`AGENTS.md`, the assistant's rules and
skills, the checks, the questions of the assistant's score, the change plan) has to
show: `tests/incidents` passing, the score before and after, and the cost before and
after.

## Week of 2026-12-21

The parts of the loop exist. The loop itself has not turned once: the agent is
switched off, and no night has run by schedule.

| Number | Value |
| --- | --- |
| Checks on a booted image | 116 in the script. On the last image tested (`c55d227`, 2026-12-23): boot test 112 passed, 0 failed; Nvidia version installed from its ISO 116 passed, 0 failed. Standard version installed from its ISO (`b9184bd`): 113 passed, 0 failed |
| Unit tests | 870 and more across eight areas |
| Past incidents replayed | 15 |
| Assistant score | see `docs/assistant-eval.md` for the first one on record |
| Nights with a nightly run | 0 by schedule; 2 runs by hand on the X280 (83 passed, 6 failed: checks newer than its image) |
| Hours from a failure to a pull request | not measurable: the agent is off |
| Agent's pull requests merged unchanged | none opened |
| Defects found by people instead of tests | 6 this week: the empty Model box, Tips cards off the window, Win+A doing nothing, a cloud drive listed as "starting" on a real PC, the login screen staying English, Zalo's blank page in a web app |
| Cost of the agent | 0 |

Found by a person or a real PC, and what was added so that a test finds it next time:

- **Empty Model box in Settings > AI** (seen on the X280 in Vietnamese): fixed; an
  incident entry guards the fix. A check that opens the page and reads the box is not
  there yet.
- **A cloud drive listed as "starting" although it worked** (X280: home folders are
  under `/var/home`, which no test container has): fixed, with a unit test that
  reaches the folder through a link.
- **Tips cards off the window, Win+A**: fixed earlier this week; both have a check on a
  booted image and an incident entry.
- **Zalo draws a blank page in a web app**: open.

Found by the install test rather than a person, and worth the same note: the Nvidia
version needed seven install tests in all, and each of the later ones showed the next defect (libraries at
two versions, the security policy not rebuilt, home folders inside the image, the base
image's own changes overwritten). The first two runs said only "black screen" and "the
checks did not finish"; what found the cause was making the test bring back facts
(the system's log from a text console, then owners, labels and what the policy
refused). A test that fails should come back with what a person would look at next.

What holds the loop back, in order:

1. The agent is off. It needs a key, a spending limit and the switch (`AGENT_ENABLED`),
   which are the user's.
2. No night runs by itself. It needs a test account that signs in by itself and the
   schedule on the Mac.
3. Reports from PCs have nowhere to go: no receiver, and no privacy page yet.
4. `stable` has never been promoted.

Level of freedom: pull requests only. Nothing merges without a person.

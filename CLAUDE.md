# CLAUDE.md

Claude Code entry point. The rules for every session on this repository (the owner's PC or a cloud session) are in
`AGENTS.md`; the project notes (status, decisions, knowledge) are in `team/`. Follow them.

@AGENTS.md
@team/STATUS.md

## Claude Code specifics

- Work the way AGENTS.md §0-§2 says: `git pull` first, experiments on a `beta/<name>` branch, notes updated and pushed at the end.
  The old "start/end a turn with tools/handoff.py" ritual and everything about OpenCode are not used any more.
- Claude's private memory is **history** and is not available in cloud sessions: write project knowledge in `team/`, never only in private memory.
- Commit trailer: the one your harness asks for (`Co-Authored-By: Claude <model> <noreply@anthropic.com>`).
- Temporary files go in the scratchpad directory of the session, not in `/tmp` and not in the repository. The scratchpad
  is wiped by a reboot: anything worth keeping goes into `tools/` or `team/`.
- The tablet's temporary password is read from the conversation by a helper that lives in the scratchpad and prints nothing:
  never put it, or the helper, in the repository (D-025).
- Language: chat in Italian, repository in English (D-005).

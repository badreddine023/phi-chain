# Advanced Git Commands Guide

This guide explains four Git commands that are useful when normal add, commit, and push workflows are not enough:

- `git stash` for temporary work-in-progress changes
- `git cherry-pick` for moving selected commits
- `git revert` for safely undoing shared history
- `git reset` for reorganizing local history

The examples use modern Git syntax and assume that the working repository is already configured with a remote named `origin`.

## Before using advanced commands

Check the current state before changing history:

```bash
git status
git branch --show-current
git log --oneline --decorate -10
git remote -v
```

Create a safety reference when working on important local changes:

```bash
git branch backup-before-history-change
```

On shared branches such as `main`, prefer new commits (`git revert`) over rewriting history (`git reset` or force-push). Never copy real credentials, tokens, or private keys into commit messages, patches, or stash descriptions.

## 1. `git stash`

### Purpose

`git stash` temporarily stores tracked work-in-progress changes so the working tree can be used for another task. A stash is local; it is not a replacement for a commit and is not automatically shared with other developers.

### Common commands

```bash
# Save tracked changes
git stash push -m "WIP: validator validation"

# Save tracked and untracked files
git stash push --include-untracked -m "WIP: deployment docs"

# List stashes
git stash list

# Inspect a stash summary
git stash show --stat stash@{0}

# Inspect the complete patch
git stash show --patch stash@{0}

# Apply a stash and keep it in the stash list
git stash apply stash@{0}

# Apply the newest stash and remove it if successful
git stash pop

# Delete one stash after verifying it is no longer needed
git stash drop stash@{0}

# Delete every stash; use with care
git stash clear
```

`git stash save` is an older form. Prefer `git stash push -m "message"` because it supports options more clearly.

### Practical workflow

You are working on a feature when an urgent fix is needed:

```bash
# Save the feature work
git stash push --include-untracked -m "WIP: feature work"

# Move to the maintenance branch
git switch main
git pull --ff-only origin main

# Create a focused fix branch
git switch -c fix/urgent-validation
# edit, test, commit, and push the fix

# Return to the feature branch
git switch feature/my-work
git stash pop
```

### Conflict handling

A stash can conflict with changes made after it was created. If `git stash pop` reports conflicts:

```bash
git status
# Resolve conflict markers in the listed files
git add <resolved-file>
git commit -m "Resolve conflicts while restoring stashed work"
```

If you want to abandon the partially applied stash, restore the working tree carefully with `git restore` or use a backup branch. Do not run destructive cleanup commands until you understand which changes are local and which came from the stash.

## 2. `git cherry-pick`

### Purpose

`git cherry-pick` applies the changes from one or more existing commits to the current branch. It creates new commit IDs on the destination branch.

Use it when a specific fix is needed on another branch but merging the full source branch would bring unrelated work.

### Common commands

```bash
# Review a commit before applying it
git show --stat --oneline <commit-hash>

# Apply one commit
git cherry-pick <commit-hash>

# Apply several individual commits
git cherry-pick <commit-hash-1> <commit-hash-2>

# Apply an inclusive range
git cherry-pick <oldest-commit>^..<newest-commit>

# Continue after resolving a conflict
git add <resolved-file>
git cherry-pick --continue

# Cancel the cherry-pick and return to the state before it started
git cherry-pick --abort

# Skip the current commit when it is no longer needed
git cherry-pick --skip
```

### Practical workflow

Apply a tested production fix from `develop` to a release branch:

```bash
git fetch origin
git switch release/v1
git pull --ff-only origin release/v1
git log --oneline origin/develop

git show --stat <fix-commit>
git cherry-pick <fix-commit>

# Run the relevant tests
git diff HEAD^ HEAD
python3 -m unittest tests.test_local_mvp -v

git push origin release/v1
```

### Important cautions

- The commit is replayed, not moved. The destination gets a new commit ID.
- A commit may depend on earlier commits; cherry-pick the required dependency chain in order.
- Do not cherry-pick a merge commit without understanding its parent selection. Use `git cherry-pick -m 1 <merge-commit>` only when the mainline parent is known.
- Verify the final diff and run tests before pushing.

## 3. `git revert`

### Purpose

`git revert` creates a new commit that reverses the effect of an earlier commit. It preserves the existing history and is the safest way to undo a change already pushed to a shared branch.

### Common commands

```bash
# Review the commit first
git show --stat --oneline <commit-hash>

# Revert one commit and open the commit message editor
git revert <commit-hash>

# Revert one commit with the default message
git revert --no-edit <commit-hash>

# Prepare a revert without committing yet
git revert --no-commit <commit-hash>

# Review and commit a grouped revert
git diff --cached
git commit -m "Revert unsafe deployment change"

# Continue after resolving a conflict
git add <resolved-file>
git revert --continue

# Cancel the revert operation
git revert --abort
```

### Practical workflow

Undo a faulty commit on `main` without rewriting shared history:

```bash
git fetch origin
git switch main
git pull --ff-only origin main
git show --stat <faulty-commit>
git revert --no-edit <faulty-commit>
python3 -m unittest tests.test_local_mvp -v
git push origin main
```

### Reverting a merge commit

A merge commit has more than one parent. You must select the parent that represents the mainline:

```bash
git show --summary <merge-commit>
git revert -m 1 <merge-commit>
```

Do not guess the `-m` value. Review the branch graph and the merge request before reverting.

## 4. `git reset`

### Purpose

`git reset` moves the current branch reference and can change the index and working tree. It is useful for local commit cleanup, but it can discard work and should not be used to rewrite a shared branch casually.

### Reset modes

| Command | Branch reference | Staging area | Working files | Typical use |
| --- | --- | --- | --- | --- |
| `git reset --soft <commit>` | Moved | Changes remain staged | Unchanged | Combine or rewrite local commits |
| `git reset --mixed <commit>` | Moved | Changes become unstaged | Unchanged | Uncommit while keeping edits |
| `git reset --hard <commit>` | Moved | Reset | Reset | Discard local changes only after backup |

The default mode is `--mixed`.

### Safe local examples

Combine the last three local commits while keeping their changes staged:

```bash
git branch backup-before-squash
git reset --soft HEAD~3
git status
git commit -m "Implement validator validation"
```

Uncommit the last commit but keep its file changes:

```bash
git reset --mixed HEAD~1
git status
git diff
```

Unstage one file without deleting its changes:

```bash
git restore --staged path/to/file
```

### Dangerous reset example

`--hard` removes local working-tree and staging changes that are not reachable from another reference:

```bash
# Create a backup first
git branch backup-before-discard

git reset --hard HEAD~1
```

Do not use `git reset --hard` on a shared branch to remove a pushed commit. Use `git revert` instead. Do not use `git push --force` on a protected branch. If rewriting a personal remote branch is genuinely required, prefer:

```bash
git push --force-with-lease origin feature/my-work
```

`--force-with-lease` is safer than `--force` because it refuses to overwrite remote work that was not present when you last fetched.

## Key differences

| Command | Main effect | Creates a new commit? | Safe for shared `main`? |
| --- | --- | ---: | --- |
| `git stash` | Temporarily stores local work | No | Yes, local-only operation |
| `git cherry-pick` | Replays selected commits | Yes | Yes, after review and tests |
| `git revert` | Adds a commit that undoes a prior commit | Yes | Yes, preferred for public history |
| `git reset` | Moves local branch history | No | Usually no; use only with an approved history rewrite |

## Recovery tools

### Find lost commits with the reflog

Git normally keeps local reference movements in the reflog:

```bash
git reflog --date=local
```

If a reset moved `HEAD` too far, inspect the reflog, create a recovery branch, and review it before restoring anything:

```bash
git branch recovery/lost-work <reflog-commit>
git log --oneline --decorate recovery/lost-work
```

The reflog is local and may expire. It is not a substitute for remote backups.

### Abort incomplete operations

```bash
git status
git merge --abort       # active merge
git rebase --abort      # active rebase
git cherry-pick --abort  # active cherry-pick
git revert --abort       # active revert
```

Run only the command that matches the operation reported by `git status`.

## Recommended workflow for this repository

1. Start from an up-to-date branch:
   ```bash
   git fetch origin
   git pull --ff-only
   ```
2. Create a focused branch for changes.
3. Use `git stash` only for temporary local work.
4. Use `git cherry-pick` for a specific reviewed fix.
5. Use `git revert` to undo pushed changes safely.
6. Use `git reset` only to clean up private local history.
7. Run tests and inspect `git diff` before pushing.
8. Keep secrets out of files, commits, stashes, and logs.

## Quick reference

```bash
git status
git stash push -m "WIP: description"
git stash list
git stash pop
git cherry-pick <commit>
git cherry-pick --abort
git revert <commit>
git revert --abort
git reset --soft HEAD~1
git reset --mixed HEAD~1
git reflog
```

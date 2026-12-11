# V0.3 — current status and instructions (2026-12-10)

**Current operational reference:** [V0.3_MIGRATION_GUIDE.md](V0.3_MIGRATION_GUIDE.md), [V0.3_REQUIREMENTS_AND_DECISIONS.md](V0.3_REQUIREMENTS_AND_DECISIONS.md), [V0.3_ARCHITECTURE.md](V0.3_ARCHITECTURE.md) and [test record](../04_Verification/V0.3_TEST_RESULTS.md). Historical sections below are retained for traceability; old root-level commands and planned dates are superseded by this V0.3 update.

# Supply–Demand Simulation — Development Guide

Version 1.1 | December 2026
Windows / PowerShell / Python 3.13 / VS Code / Git / GitHub

---

## 1. Purpose of This Document

This document provides a practical reference for developing,
maintaining, troubleshooting and synchronizing the
Supply–Demand Simulation application.

It covers:

- Git and GitHub configuration
- Daily software development workflow
- Branch and version management
- Development across multiple computers
- PowerShell and Command Prompt operations
- VS Code operations and debugging
- Python virtual environment management
- Streamlit application execution
- Common errors and troubleshooting
- Development safety and verification

Use this document alongside ENVIRONMENT_SETUP.md.

ENVIRONMENT_SETUP.md primarily covers initial environment
installation and configuration.

DEVELOPMENT_GUIDE.md primarily covers daily development,
operation, maintenance and troubleshooting.

---

## 2. Project Information

| Item | Configuration |
|---|---|
| Project | Supply–Demand Simulation |
| Repository | 04_Supply-Demand-Simulation |
| Current application version | V0.2 |
| Programming language | Python 3.13 |
| Operating system | Windows |
| Code editor | VS Code |
| Application framework | Streamlit |
| Version control | Git |
| Remote repository | GitHub |
| Virtual environment | .venv |
| Stable branch | main |
| Development branch | ui-v0.2 (verify actual name) |

### 2.1 Development Computers

The application is maintained on three computers:

- Home computer
- Office desktop
- Office laptop

The source code is synchronized through GitHub.

Each computer maintains its own Python installation,
virtual environment and local project directory.

Current home repository path:

D:\Pramod\00_MyCodes\04_Supply-Demand-Simulation

Office computer paths may differ.

### 2.2 Project-Specific Conventions

- Keep stable application versions in main.
- Develop significant updates in separate branches.
- Maintain dependencies in requirements.txt.
- Maintain environment instructions in ENVIRONMENT_SETUP.md.
- Maintain development procedures in DEVELOPMENT_GUIDE.md.
- Use START_SIMULATION.bat for normal application execution.
- Verify engineering calculations before releasing updates.

---

## 3. Understanding Git and GitHub

### 3.1 Basic Concepts

| Term | Meaning |
|---|---|
| Git | Software for tracking changes to files |
| GitHub | Online service for storing and sharing Git repositories |
| Repository | Project folder and its version history |
| Local repository | Repository stored on a computer |
| Remote repository | Repository stored on GitHub |
| Working tree | Files currently available for editing |
| Staging area | Changes selected for the next commit |
| Commit | Saved snapshot of selected changes |
| Branch | Independent line of development |
| main | Normally the stable development branch |
| origin | Default name of the remote repository |
| Upstream | Remote branch tracked by a local branch |
| Clone | Create a local copy of a repository |
| Fetch | Retrieve remote history without merging |
| Pull | Retrieve and integrate remote changes |
| Push | Upload local commits to GitHub |
| Merge | Combine changes from different branches |
| Pull request | Request to review and merge branch changes |
| Tag | Fixed reference to a specific commit |
| HEAD | Reference to the currently checked-out commit |

### 3.2 How Changes Are Synchronized

The normal workflow is:

Working files
    ↓ git add
Staging area
    ↓ git commit
Local Git repository
    ↓ git push
GitHub repository
    ↓ git pull
Local repository on another computer

Important:

- Saving a file does not upload it to GitHub.
- Committing a file does not upload it to GitHub.
- Changes become available on another computer only after
  committing and pushing them, then pulling on that computer.
- GitHub is not an automatic real-time file synchronization
  service.

---

## 4. Initial Git and GitHub Configuration

This section is mainly required when configuring a new computer.

### 4.1 Install Required Software

Install:

- Git for Windows:
  https://git-scm.com/downloads/win
- Python 3.13:
  https://www.python.org/downloads/
- Visual Studio Code:
  https://code.visualstudio.com/

Include Git Credential Manager when installing Git for Windows.

GitHub itself is a website. Installing GitHub Desktop is optional.

Obtain company approval before storing company source code
or other information on GitHub.

Use an approved private or restricted repository.

### 4.2 Verify Installation

Execute in PowerShell or the VS Code terminal:

```powershell
git --version
py -3.13 --version
code --version
```

These commands verify that Git, Python and VS Code are
available from the terminal.

If a command is not recognized, restart the terminal and
check the installation and PATH configuration.

### 4.3 Configure Git Identity

Execute once on each computer:

```powershell
git config --global user.name "Your Name"
git config --global user.email "your-approved-email@example.com"
```

Replace the example name and email with the approved identity.

Verify the configuration:

```powershell
git config --global --list
```

The Git identity identifies the author of commits.
It does not authenticate access to GitHub.

If different identities are required for personal and company
repositories, configure the identity inside the relevant repository
without the --global option.

```powershell
git config user.name "Your Name"
git config user.email "your-approved-email@example.com"
```

Check the effective identity:

```powershell
git config user.name
git config user.email
```

### 4.4 GitHub Authentication

1. Sign in to GitHub using a web browser.
2. Confirm that the account has access to the repository.
3. Use HTTPS when cloning the repository.
4. Complete the Git Credential Manager browser authentication
   when requested.

GitHub account passwords are not used directly for Git
operations over HTTPS.

Use approved authentication methods, such as Git Credential
Manager or a personal access token when necessary.

Never store access tokens or passwords in source code.

### 4.5 Configure an Existing Repository on a New Computer

For the existing Supply–Demand Simulation project, do not
create another GitHub repository or execute git init.

Open GitHub, navigate to the existing repository and copy
its HTTPS URL from the Code menu.

Navigate to the parent directory where the project should
be stored.

Example:

```powershell
cd "D:\Pramod\00_MyCodes"
```

Clone the repository:

```powershell
git clone "ACTUAL_REPOSITORY_URL"
```

Replace ACTUAL_REPOSITORY_URL with the copied HTTPS URL.

Open the repository:

```powershell
cd 04_Supply-Demand-Simulation
code .
```

Verify the repository:

```powershell
git status
git remote -v
git branch -a
```

Follow ENVIRONMENT_SETUP.md to create the virtual
environment and install dependencies.

Cloning is normally required only once per computer.

### 4.6 Create a Completely New Repository

This procedure is for future independent projects only.

For a new project, create an approved private repository
on GitHub and clone it to the computer.

Alternatively, if the project already exists locally,
create an empty repository on GitHub and initialize Git
inside the local project folder:

```powershell
git init -b main
git status
```

Prepare .gitignore before staging files.

Stage only the intended files and create the initial commit.

```powershell
git add README.md
git commit -m "Initial commit"
git remote add origin "ACTUAL_REPOSITORY_URL"
git push -u origin main
```

The README.md file must exist before staging it.
Stage other approved project files as required.

Do not use this procedure inside an already configured
Git repository.

### 4.7 Inspect or Change the Remote Repository

Check the connected repository:

```powershell
git remote -v
```

Expected structure:

```text
origin  https://github.com/OWNER/REPOSITORY.git (fetch)
origin  https://github.com/OWNER/REPOSITORY.git (push)
```

Change the remote URL only when deliberately migrating
or correcting the repository connection:

```powershell
git remote set-url origin "ACTUAL_REPOSITORY_URL"
```

Normally, the remote URL does not need to be changed.

---

## 5. Terminal Operations

### 5.1 Understanding the Terminal

The VS Code terminal is an interface for executing commands.

It can run different shells, including:

- PowerShell
- Command Prompt (CMD)
- Git Bash

PowerShell is the default recommended shell for this project.

Open the VS Code terminal using Ctrl + backtick (`).

To change the terminal shell:

1. Open the Command Palette using Ctrl+Shift+P.
2. Search for Terminal: Select Default Profile.
3. Select PowerShell or Command Prompt.
4. Open a new terminal.

Most Git commands work identically in both PowerShell
and Command Prompt.

File management and environment activation commands
may differ.

### 5.2 Common PowerShell Commands

| Command | Purpose |
|---|---|
| Get-Location | Display current directory |
| pwd | Shortcut for current directory |
| Get-ChildItem | List files and folders |
| dir | List files and folders |
| ls | List files and folders |
| cd folder | Enter a folder |
| cd .. | Move to parent directory |
| cd ~ | Move to user home directory |
| cd "D:\path" | Change directory and drive |
| Push-Location "D:\path" | Temporarily change directory |
| Pop-Location | Return to previous saved directory |
| mkdir docs | Create a folder |
| New-Item notes.txt | Create a file |
| Get-Content notes.txt | Display file contents |
| Copy-Item source.txt backup.txt | Copy a file |
| Move-Item source.txt docs/ | Move a file |
| Rename-Item old.txt new.txt | Rename a file |
| Remove-Item file.txt | Delete a file |
| code . | Open current folder in VS Code |
| explorer . | Open current folder in File Explorer |
| cls | Clear terminal display |
| exit | Close the current terminal shell |

Precautions:

- Use quotation marks around paths containing spaces.
- Verify the current directory before modifying files.
- Remove-Item may delete files without using the Recycle Bin.
- Avoid recursive or forced deletion unless fully understood.
- cd - is not reliable in Windows PowerShell 5.1.
  Use Push-Location and Pop-Location instead.

### 5.3 PowerShell and Command Prompt Comparison

| Operation | PowerShell | Command Prompt |
|---|---|---|
| Current directory | Get-Location | cd |
| List files | Get-ChildItem | dir |
| Change drive and directory | cd "D:\path" | cd /d "D:\path" |
| Parent directory | cd .. | cd .. |
| Create folder | mkdir docs | mkdir docs |
| Display file | Get-Content file.txt | type file.txt |
| Copy file | Copy-Item | copy |
| Move file | Move-Item | move |
| Rename file | Rename-Item | ren |
| Delete file | Remove-Item | del |
| Clear screen | cls | cls |
| Open VS Code | code . | code . |

### 5.4 Useful Terminal Keyboard Operations

| Shortcut | Purpose |
|---|---|
| Tab | Complete command or file path |
| Up arrow | Retrieve previous command |
| Down arrow | Navigate command history |
| Ctrl+C | Interrupt running command |
| Ctrl+Shift+C | Copy selected terminal text in VS Code |
| Ctrl+Shift+V | Paste into VS Code terminal |
| Home / End | Move to beginning / end of command |

### 5.5 Verify Current Project Directory

Before executing Git or Python commands:

```powershell
Get-Location
git rev-parse --show-toplevel
```

The second command displays the root directory of the
current Git repository.

If Git reports that the directory is not a repository,
navigate to the correct project folder.

---

## 6. Daily Development Workflow

Follow this procedure whenever working on any of the
three development computers.

### 6.1 Before Starting Work

Open the existing project in VS Code.

Check the current repository and branch:

```powershell
git status
git branch --show-current
git remote -v
```

Confirm that:

- The correct repository is open.
- The intended development branch is selected.
- There are no unexpected local changes.

If working on V0.2, switch to the development branch:

```powershell
git switch ui-v0.2
```

This assumes the branch already exists locally.

Pull the latest changes:

```powershell
git pull --ff-only
```

The --ff-only option prevents Git from automatically
creating a merge commit when local and remote histories
have diverged.

If the command fails, investigate before continuing.

### 6.2 During Development

- Modify the required source files.
- Save files using Ctrl+S.
- Execute and test the application.
- Review unexpected errors.
- Keep changes focused on the intended task.
- Avoid unrelated formatting or calculation changes.
- Update documentation when necessary.

Review changes at any time:

```powershell
git status
git diff
```

git status identifies modified, staged and untracked files.

git diff displays unstaged changes in tracked files.

New untracked files must be reviewed separately.

### 6.3 Before Completing Work

Run the existing unit test command:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

Review the test results and confirm that the expected
tests were actually discovered.

Check the changed files:

```powershell
git status
git diff
```

Stage the intended files:

```powershell
git add app.py
```

To stage multiple selected files:

```powershell
git add app.py DEVELOPMENT_GUIDE.md
```

To stage all changes:

```powershell
git add .
```

Use git add . only after confirming that all changed and
untracked files are intended for the commit.

Review staged changes:

```powershell
git diff --staged
```

Commit the changes:

```powershell
git commit -m "Update bilingual application header"
```

Use a meaningful message describing the completed work.

Upload the commit to GitHub:

```powershell
git push
```

Verify synchronization:

```powershell
git status
git log -1 --oneline
```

Expected status:

```text
Your branch is up to date with 'origin/ui-v0.2'.
nothing to commit, working tree clean
```

The exact branch name depends on the selected branch.

### 6.4 Recommended Commit Messages

Examples:

```text
Add CHP input validation
Update battery SOC display
Fix Streamlit layout issue
Improve Japanese interface labels
Update development documentation
Add simulation regression tests
```

Commit messages should explain what changed.

Prefer separate commits for independent changes rather
than combining unrelated work into one large commit.

---

## 7. Branch Management

### 7.1 Purpose of Branches

A branch allows new features and improvements to be
developed without directly modifying the stable branch.

Recommended structure:

```text
main
 ├── ui-v0.2
 ├── feature/financial-analysis
 ├── feature/chp-improvements
 └── fix/input-validation
```

Only ui-v0.2 is the documented current development branch.
The remaining branch names are future examples.

### 7.2 Check Available Branches

```powershell
git branch
```

Displays local branches.

```powershell
git branch -r
```

Displays known remote branches.

```powershell
git branch -a
```

Displays both local and remote branches.

```powershell
git branch -vv
```

Displays local branches and their upstream connections.

The asterisk (*) identifies the currently selected branch.

### 7.3 Create a New Development Branch

Use this procedure when beginning a new independent
development task.

First verify that the working tree is clean.

```powershell
git status
git switch main
git pull --ff-only
```

Create and switch to a new branch:

```powershell
git switch -c feature/financial-analysis
```

Replace feature/financial-analysis with the desired
branch name.

The new branch starts from the currently selected commit.

Publish the branch to GitHub:

```powershell
git push -u origin feature/financial-analysis
```

The -u option establishes the upstream connection.

Subsequent updates can normally use:

```powershell
git pull --ff-only
git push
```

Do not recreate a branch that already exists.

### 7.4 Switch Between Existing Branches

Switch to the stable branch:

```powershell
git switch main
```

Switch to the V0.2 development branch:

```powershell
git switch ui-v0.2
```

Check the selected branch:

```powershell
git branch --show-current
```

Switching branches changes the working files to match
the selected branch.

Save and review local changes before switching.

Git may prevent switching if local changes would be
overwritten. Do not force the switch.

### 7.5 Access an Existing GitHub Branch on Another Computer

This procedure is required when a branch was created on
one computer and is not yet available locally on another.

Example:

A development branch was created on the office desktop
and needs to be accessed on the office laptop.

Step 1: Check local status.

```powershell
git status
```

Proceed only when local changes have been safely handled.

Step 2: Retrieve remote branch information.

```powershell
git fetch origin
git branch -a
```

Expected branch structure:

```text
* main
  remotes/origin/main
  remotes/origin/ui-v0.2
```

Step 3: Create a local tracking branch.

```powershell
git switch --track origin/ui-v0.2
```

This command creates the local branch and connects it
to the existing GitHub branch.

Execute this command only if the local branch does not
already exist.

If the branch already exists locally, use:

```powershell
git switch ui-v0.2
```

Step 4: Retrieve the latest updates.

```powershell
git pull --ff-only
```

Step 5: Verify synchronization.

```powershell
git status
git branch -vv
git log -1 --oneline
```

The selected branch should be ui-v0.2 and should track
origin/ui-v0.2.

Compare the latest commit ID with the desktop or GitHub
if necessary.

Important:

- Confirm the actual branch name before using commands.
- ui-v0.2 and ui-v0.2 are different branch names.
- Do not merge the branch into main simply to access it
  from another computer.
- The branch must have been pushed from the original
  computer before it can be retrieved.

### 7.6 Configure a Missing Upstream Connection

If git pull or git push reports that the current branch
has no upstream, check:

```powershell
git branch -vv
git branch -r
```

If the matching remote branch already exists:

```powershell
git branch --set-upstream-to=origin/ui-v0.2 ui-v0.2
```

If the local branch has not yet been published:

```powershell
git push -u origin ui-v0.2
```

Use the command appropriate to the actual situation.

### 7.7 Merge a Completed Branch into Main

For this project, use a GitHub pull request after
development and testing are complete.

Procedure:

1. Complete the development work.
2. Run tests and verify engineering calculations.
3. Commit and push all intended changes.
4. Open the repository on GitHub.
5. Open Pull requests.
6. Select New pull request.
7. Set base branch to main.
8. Set compare branch to the development branch.
9. Review the changed files and commit history.
10. Create the pull request.
11. Obtain the required review or approval.
12. Merge using the approved merge method.

After merging, update the local main branch:

```powershell
git switch main
git pull --ff-only
```

A pull request is not the same as git pull.

A pull request is a review and integration process
between branches.

### 7.8 Delete a Completed Branch

Delete a branch only after confirming that the work has
been integrated or otherwise safely retained.

Switch away from the branch:

```powershell
git switch main
git pull --ff-only
```

Delete the local branch:

```powershell
git branch -d ui-v0.2
```

Delete the remote branch, if approved:

```powershell
git push origin --delete ui-v0.2
```

Clean outdated remote branch references:

```powershell
git fetch --prune
```

The -d option normally refuses to delete an unmerged
branch.

After a squash merge, Git may still report that the branch
is unmerged. Verify the GitHub pull request and retained
changes before taking further action.

Do not use git branch -D as a routine command.

---

## 8. Development Across Multiple Computers

### 8.1 General Principle

Each computer contains an independent local repository.

GitHub acts as the central synchronization point.

Always complete the following cycle:

Computer A:

```powershell
git status
git diff
git add app.py
git diff --staged
git commit -m "Describe completed work"
git push
```

Computer B:

```powershell
git status
git switch ui-v0.2
git pull --ff-only
```

This assumes that the intended branch exists locally
and that there are no unresolved local changes.

If the branch does not exist locally, follow Section 7.5.

### 8.2 Recommended Daily Routine

Before leaving one computer:

- Save all files.
- Review changes.
- Run appropriate tests.
- Commit intended changes.
- Push to GitHub.
- Confirm successful synchronization.

Before starting on another computer:

- Open the correct repository.
- Check local status.
- Confirm the correct branch.
- Pull the latest changes.
- Update dependencies if required.
- Continue development.

### 8.3 What Is Synchronized?

| Item | Synchronized through GitHub? |
|---|---|
| Tracked Python source files | Yes |
| Tracked documentation | Yes |
| requirements.txt | Yes |
| Tracked batch files | Yes |
| Tracked application configuration | Yes |
| Git branches and commits | Yes, when pushed |
| Local virtual environment | No |
| Installed Python packages | No |
| Local uncommitted changes | No |
| Local Git stash | No |
| Ignored files | Normally no |
| Computer-specific settings | Normally no |

The .venv folder must remain independent on each computer.

### 8.4 Avoiding Synchronization Problems

- Pull before editing.
- Push before moving to another computer.
- Work on the intended branch.
- Avoid simultaneous independent edits to the same files.
- Do not copy the entire .venv between computers.
- Do not overwrite local changes without reviewing them.
- Do not synchronize the same working repository through
  competing file synchronization services without an
  approved workflow.

---

## 9. Git Version and Release Management

### 9.1 Difference Between Branches and Tags

A branch continues to move as new commits are added.

A tag identifies a specific commit and is normally kept fixed.

Example:

- main: stable development line
- ui-v0.2: active development line
- v0.1: verified historical baseline
- v0.2: verified V0.2 release

Do not assume that a version tag exists merely because
the application displays that version number.

### 9.2 Review Commit History

```powershell
git log --oneline -10
```

Displays the ten most recent commits.

```powershell
git log --oneline --graph --decorate --all -20
```

Displays branch relationships and recent history.

```powershell
git show COMMIT_ID
```

Displays the details of a specific commit.

Replace COMMIT_ID with the actual commit identifier.

### 9.3 Create a Version Tag

First verify the exact release commit:

```powershell
git status
git log -1 --oneline
git tag --list
```

Create an annotated tag for a verified release:

```powershell
git tag -a v0.2 -m "Verified V0.2 release"
```

Publish the tag:

```powershell
git push origin v0.2
```

To tag a specific historical commit:

```powershell
git tag -a v0.1 COMMIT_ID -m "Verified V0.1 baseline"
```

Replace COMMIT_ID with the verified baseline commit.

Do not create a tag on the current commit if the intended
version belongs to an earlier commit.

Do not overwrite an existing published version tag.

### 9.4 Retrieve Tags on Another Computer

```powershell
git fetch --tags
git tag --list
```

### 9.5 Inspect an Older Version

```powershell
git show v0.1
```

To temporarily inspect the complete older working files:

```powershell
git switch --detach v0.1
```

This creates a detached HEAD state.

Return to the normal development branch afterward:

```powershell
git switch ui-v0.2
```

If development based on the older version is necessary,
create a new branch instead:

```powershell
git switch -c investigation/v0.1 v0.1
```

### 9.6 GitHub Releases

A GitHub release can be created from a verified tag.

Use releases when distributing an approved application
version or documenting significant changes.

Include:

- Version number
- Release date
- New features
- Fixed issues
- Known limitations
- Required dependency changes
- Verification status

A tag or release does not by itself prove that the
engineering calculations are correct.

---

## 10. Git Troubleshooting

### 10.1 Standard Diagnostic Commands

When a Git problem occurs, first execute:

```powershell
git status
git branch -vv
git remote -v
git log --oneline -5
```

These commands help identify the current branch,
upstream connection, repository URL and recent commits.

Do not immediately reset or delete files.

### 10.2 Local Changes Prevent Pulling or Switching

Check the changes:

```powershell
git status
git diff
```

If the changes are complete and valid, commit them.

If the changes are temporary, use Git stash:

```powershell
git stash push -u -m "Temporary local work"
```

The -u option also includes untracked files, but not
normally ignored files.

Check stored changes:

```powershell
git stash list
```

Pull the required updates:

```powershell
git pull --ff-only
```

Restore the temporary changes on the appropriate branch:

```powershell
git stash apply
```

Review and test the restored changes.

After confirming that they have been safely restored,
remove the corresponding stash entry:

```powershell
git stash list
git stash drop 'stash@{0}'
```

Confirm that stash@{0} is the intended entry before
deleting it.

Stash application may cause conflicts if the same
files have changed.

A stash is local to the computer and is not uploaded
by git push.

### 10.3 Push Rejected — Remote Contains New Changes

Possible cause:

Another computer has already pushed new commits.

Retrieve remote information:

```powershell
git fetch origin
git status
git branch -vv
```

Inspect differences:

```powershell
git log --oneline --left-right 'HEAD...@{upstream}'
```

If the branch is only behind, use:

```powershell
git pull --ff-only
```

If both local and remote branches contain independent
commits, their histories have diverged.

Review the commits before deciding whether to merge
or rebase.

Do not force push to resolve this problem.

### 10.4 Merge Conflicts

A merge conflict occurs when Git cannot automatically
combine competing changes.

General procedure:

1. Execute git status.
2. Identify the conflicting files.
3. Open the files in VS Code.
4. Review the current and incoming changes.
5. Use the Merge Editor where appropriate.
6. Preserve the correct final content.
7. Save the resolved files.
8. Stage the resolved files.
9. Complete the merge or rebase as applicable.
10. Run tests and verify the application.

For engineering calculation files, do not blindly select
Accept Current or Accept Incoming.

If an ordinary merge is in progress and should be cancelled:

```powershell
git merge --abort
```

If a rebase is in progress and should be cancelled:

```powershell
git rebase --abort
```

Check git status first to determine which operation
is actually in progress.

### 10.5 Git Fetch Does Not Show the Expected Branch

Execute:

```powershell
git remote -v
git fetch origin
git branch -r
git ls-remote --heads origin
```

Possible causes:

- The branch was not pushed from the original computer.
- The branch name is incorrect.
- The wrong repository is connected.
- The remote branch was deleted.
- The clone was configured to fetch only selected branches.

If the branch exists remotely but is excluded by the
local fetch configuration, inspect:

```powershell
git config --get-all remote.origin.fetch
```

Seek assistance before changing the fetch configuration.

### 10.6 Authentication or Permission Errors

Check:

- Internet connection
- GitHub login status
- Correct repository URL
- Repository access permission
- Git Credential Manager configuration
- Company network or security restrictions

Inspect the remote:

```powershell
git remote -v
```

If Git requests authentication, use the approved
GitHub authentication method.

Do not paste access tokens into shared terminal logs
or troubleshooting messages.

### 10.7 Undo Staging Without Deleting Changes

```powershell
git restore --staged app.py
```

This removes the file from the staging area but retains
the working changes.

### 10.8 Discard Uncommitted File Changes

First inspect:

```powershell
git diff -- app.py
```

Only if the changes are definitely unwanted:

```powershell
git restore app.py
```

Warning:

This discards unstaged changes to the selected tracked file
by restoring it from the staging area.

Uncommitted changes may not be recoverable.

### 10.9 Correct an Already Published Commit

For a normal non-merge commit, prefer creating a
corrective commit or using git revert:

```powershell
git revert COMMIT_ID
```

git revert creates a new commit that reverses the
selected commit.

Review and test the result before pushing.

Avoid rewriting shared branch history.

### 10.10 Commands Requiring Special Precaution

| Command | Risk |
|---|---|
| git reset --hard | Discards tracked local changes and may move branch history |
| git clean -fd | Deletes untracked files and folders |
| git clean -fdx | Also deletes ignored files, potentially including .venv |
| git push --force | May overwrite remote branch history |
| git branch -D | Forces local branch deletion |
| git restore . | Discards unstaged tracked changes across the selected path |
| git stash clear | Deletes all local stash entries |

These commands should not be used during routine
development without understanding their consequences.

### 10.11 Exit the Git Pager

Commands such as git diff, git diff --staged and git log
may open a pager (less) when displaying long outputs.

This is normal behavior and does not indicate an error.

| Key | Purpose |
|---|---|
| Q | Quit pager and return to terminal |
| Space | Scroll down one page |
| B | Scroll up one page |
| Enter | Scroll down one line |
| G | Go to the end |
| g | Go to the beginning |
| / | Search for text |

Useful alternative commands:

- `git diff --staged --stat`: Display a short summary.
- `git diff --staged --name-only`: List staged files.
- `git --no-pager diff --staged`: Display without pager.

Exiting the pager does not modify files, cancel staging
or change the Git repository.

---

## 11. VS Code Operations

### 11.1 Recommended Extensions

| Extension | Purpose |
|---|---|
| Python (Microsoft) | Python development and interpreter selection |
| Pylance | Python code analysis and completion |
| Python Debugger | Python debugging |
| Ruff (optional) | Linting and formatting |
| GitLens (optional) | Enhanced Git history and file annotations |

VS Code includes built-in Git support and Markdown preview.

Additional extensions should be installed only when useful
and permitted by company policy.

Agree on formatting settings before enabling automatic
formatting across the project.

### 11.2 Essential Keyboard Shortcuts

| Shortcut | Purpose |
|---|---|
| Ctrl+Shift+P | Open Command Palette |
| Ctrl+P | Open file by name |
| Ctrl+` | Toggle terminal |
| Ctrl+Shift+E | Open File Explorer |
| Ctrl+Shift+G | Open Source Control |
| Ctrl+Shift+D | Open Run and Debug |
| Ctrl+Shift+X | Open Extensions |
| Ctrl+S | Save current file |
| Ctrl+K, S | Save all files |
| Ctrl+F | Find in current file |
| Ctrl+H | Replace in current file |
| Ctrl+Shift+F | Search entire project |
| Ctrl+/ | Toggle line comment |
| Ctrl+Space | Show code completion |
| F12 | Go to definition |
| Shift+F12 | Find references |
| F2 | Rename symbol |
| F5 | Start or continue debugging |
| F9 | Toggle breakpoint |
| F10 | Debug: step over |
| F11 | Debug: step into |
| Shift+F11 | Debug: step out |
| Shift+F5 | Stop debugging |
| Shift+Alt+F | Format document |
| Ctrl+Shift+V | Preview Markdown |
| Ctrl+K, V | Open Markdown preview beside editor |
| Ctrl+Z | Undo |
| Ctrl+Y | Redo |

### 11.3 Open the Project Correctly

From the project root:

```powershell
code .
```

Alternatively, use File > Open Folder in VS Code.

Open the repository root rather than only an individual
Python file.

This allows VS Code to detect Git, project settings
and the virtual environment.

### 11.4 Select the Python Interpreter

1. Press Ctrl+Shift+P.
2. Search for Python: Select Interpreter.
3. Select the project's .venv interpreter.

Expected interpreter path:

```text
.venv\Scripts\python.exe
```

Verify from the terminal:

```powershell
python -c "import sys; print(sys.executable)"
```

If the terminal uses a different interpreter, open a
new terminal or activate the virtual environment manually.

### 11.5 Git Operations Through VS Code

Open Source Control using Ctrl+Shift+G.

Typical operations:

1. Review modified files.
2. Click a file to inspect its changes.
3. Click + to stage intended files.
4. Enter a meaningful commit message.
5. Select Commit.
6. Select Push.

The branch name is normally displayed in the
bottom-left status bar.

Click the branch name to switch branches.

Initially, prefer explicit Pull and Push operations
instead of Sync Changes, so that the effect of each
operation remains clear.

### 11.6 Debugging Python Code

For normal Python scripts:

1. Open the relevant Python file.
2. Set a breakpoint using F9.
3. Start debugging using F5.
4. Inspect variable values.
5. Use F10 and F11 to follow execution.
6. Stop debugging using Shift+F5.

For Streamlit, normal script debugging may not reproduce
the application execution environment.

Use a module-based Streamlit debug configuration when
necessary.

Example launch.json configuration, assuming app.py is
the application entry point:

```json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Debug Streamlit",
            "type": "debugpy",
            "request": "launch",
            "module": "streamlit",
            "args": ["run", "${workspaceFolder}/app.py"],
            "console": "integratedTerminal",
            "cwd": "${workspaceFolder}"
        }
    ]
}
```

The file is normally stored in:

```text
.vscode/launch.json
```

Do not overwrite an existing launch.json configuration.
Add the new configuration only if required.

Stop the normally running Streamlit server before
starting the debugging instance.

---

## 12. Python Virtual Environment Management

### 12.1 Purpose of a Virtual Environment

A virtual environment isolates the Python packages
required by this project from other Python projects.

Each computer must have its own .venv.

The virtual environment itself should not be uploaded
to GitHub.

### 12.2 Create a Virtual Environment

Required when configuring a new computer or rebuilding
an existing environment.

From the repository root:

```powershell
py -3.13 -m venv .venv
```

Do not recreate a functioning environment unnecessarily.

### 12.3 Activate the Virtual Environment

PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

The terminal prompt normally displays:

```text
(.venv)
```

Activation affects only the current terminal session.

Deactivate:

```powershell
deactivate
```

### 12.4 Execute Python Without Activation

Activation is optional if the project interpreter is
called directly.

```powershell
.\.venv\Scripts\python.exe --version
```

This approach avoids ambiguity about which Python
installation is being used.

### 12.5 Install Project Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

This installs the packages specified in requirements.txt
into the project's virtual environment.

Execute when:

- Configuring a new computer.
- Creating a new virtual environment.
- Pulling updates that modify requirements.txt.
- Resolving missing package errors.

### 12.6 Inspect Installed Packages

```powershell
.\.venv\Scripts\python.exe -m pip list
```

Check dependency compatibility:

```powershell
.\.venv\Scripts\python.exe -m pip check
```

Inspect a specific package:

```powershell
.\.venv\Scripts\python.exe -m pip show streamlit
```

### 12.7 Install an Additional Package

Example:

```powershell
.\.venv\Scripts\python.exe -m pip install PACKAGE_NAME
```

Replace PACKAGE_NAME with the required package.

If the package is necessary for the application, update
requirements.txt using the project's agreed dependency
management convention.

Commit the requirements.txt change so that other
computers can install the same dependency.

### 12.8 Record Installed Dependencies

Inspect the current environment:

```powershell
.\.venv\Scripts\python.exe -m pip freeze
```

To save a temporary dependency snapshot:

```powershell
.\.venv\Scripts\python.exe -m pip freeze > requirements_snapshot.txt
```

Review the snapshot before using it to update requirements.txt.

Do not automatically overwrite requirements.txt with
pip freeze output because the environment may contain
unrelated or temporary packages.

### 12.9 PowerShell Activation Policy Error

If PowerShell blocks Activate.ps1, first inspect:

```powershell
Get-ExecutionPolicy -List
```

On a company computer, do not override organizational
security policies without approval.

Activation is not mandatory.

Use the project interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip list
```

Alternatively, use Command Prompt activation if permitted.

### 12.10 Missing Python Module Error

Example:

```text
ModuleNotFoundError: No module named 'streamlit'
```

Check the selected interpreter:

```powershell
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
```

Check whether the package is installed:

```powershell
.\.venv\Scripts\python.exe -m pip show streamlit
```

Install the documented dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Do not install packages globally merely to resolve a
project-specific import error.

---

## 13. Streamlit Application Execution

### 13.1 Recommended Normal Execution

Double-click:

```text
START_SIMULATION.bat
```

Execute from the existing project directory.

The batch file provides the project's normal startup
procedure.

Keep the application console open while using Streamlit.

### 13.2 Manual Execution From PowerShell

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If the virtual environment is already activated:

```powershell
streamlit run app.py
```

These examples assume app.py remains the entry point.

The browser normally opens automatically.

Default local address:

```text
http://localhost:8501
```

### 13.3 Stop the Application

In the terminal running Streamlit:

```text
Ctrl+C
```

Confirm termination if prompted.

Closing the browser does not stop the Streamlit server.

Closing the dedicated batch-file console also stops
its normal foreground application process.

### 13.4 Rerun or Restart the Application

After saving Python source changes, Streamlit may
display an option to rerun the application.

Use Rerun or Always rerun as appropriate.

Restart the application when:

- Changing dependencies.
- Changing Streamlit configuration.
- Changing themes.
- Imported module changes are not reflected.
- The application behaves unexpectedly after an update.

### 13.5 Port Already in Use

If port 8501 is already occupied, first check whether
another Streamlit instance is running.

Stop the unnecessary instance.

For temporary local testing on another port:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
```

Inspect processes using port 8501:

```powershell
Get-NetTCPConnection -LocalPort 8501 -State Listen
```

Alternative command:

```powershell
netstat -ano | findstr :8501
```

Identify the process before terminating anything.

Do not terminate unknown system or company processes.

#### Automatic Port Selection in START_SIMULATION.bat

Avoid specifying a fixed port in the normal startup
command unless a specific port is required.

Recommended startup command:

    ".venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1

Removing --server.port 8501 allows Streamlit to select
another available port when the default port is occupied,
provided no fixed port is configured elsewhere.

If the following error appears:

    Port 8501 is not available

Check whether another Streamlit instance is running.

To inspect the port:

    netstat -ano | findstr :8501

Stop the previous Streamlit instance using Ctrl+C
in its original terminal.

Closing the browser does not stop the server.

Avoid running multiple instances unnecessarily.

### 13.6 Local-Only Execution

For explicitly local-only execution:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Do not expose the application to other computers or
public networks without company approval.

### 13.7 Common Streamlit Problems

| Problem | Initial action |
|---|---|
| Streamlit command not recognized | Check interpreter and installed dependencies |
| Browser does not open | Open the local URL shown in the terminal |
| Application does not update | Save files, rerun or restart |
| Port already in use | Stop previous instance or use another local port |
| ModuleNotFoundError | Install documented project dependencies |
| FileNotFoundError | Verify project directory and file path |
| Application shows traceback | Inspect terminal error and referenced source line |
| Old version displayed | Check Git branch, commit and running server |

---

## 14. General Python Troubleshooting

### 14.1 Common Error Types

| Error | Typical meaning |
|---|---|
| SyntaxError | Invalid Python syntax |
| IndentationError | Incorrect indentation |
| NameError | Variable or function name not defined |
| TypeError | Incorrect data type or function arguments |
| ValueError | Value is unsuitable for the operation |
| KeyError | Dictionary key or column not found |
| IndexError | List or array index outside valid range |
| FileNotFoundError | Required file or path does not exist |
| ModuleNotFoundError | Python module is unavailable |
| PermissionError | File or operation access is restricted |
| ZeroDivisionError | Attempt to divide by zero |
| AttributeError | Object does not have the requested attribute |

### 14.2 Read a Python Traceback

When an error occurs:

1. Read the final error type and message.
2. Identify the referenced project file.
3. Identify the line number.
4. Inspect the variables and function arguments.
5. Determine whether the problem originates from input,
   environment, syntax or application logic.
6. Correct the cause and rerun the relevant test.

Do not modify engineering calculation logic solely to
remove an error message.

### 14.3 Check Python Installation and Interpreter

```powershell
py -0p
```

Lists Python installations known to the Windows launcher.

```powershell
where.exe python
```

Lists Python executables available through PATH.

```powershell
.\.venv\Scripts\python.exe --version
```

Checks the project-specific Python version.

```powershell
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
```

Displays the exact interpreter path.

### 14.4 Check Python Syntax

```powershell
.\.venv\Scripts\python.exe -m py_compile app.py
```

Checks whether app.py can be compiled without a syntax
error.

This does not verify runtime behavior or engineering
calculation correctness.

### 14.5 Information to Collect When Requesting Support

When reporting a technical problem, provide:

- Computer being used.
- Current Git branch.
- Current application version.
- Latest commit ID.
- Command executed.
- Complete error message.
- Relevant file name and line number.
- Expected behavior.
- Actual behavior.
- Recent changes.

Useful diagnostic commands:

```powershell
git status
git branch --show-current
git log -1 --oneline
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
```

Remove confidential information before sharing logs,
screenshots or source code.

---

## 15. File Management and Git Ignore

### 15.1 Purpose of .gitignore

The .gitignore file specifies files and directories
that Git should normally exclude from tracking.

Typical project exclusions include:

```gitignore
.venv/
__pycache__/
*.pyc
.pytest_cache/
.env
.streamlit/secrets.toml
```

Additional exclusions may be necessary for confidential
input data, generated output and computer-specific files.

Review the existing .gitignore before making changes.

Do not automatically ignore all Excel or CSV files,
because approved test data may be required by the project.

### 15.2 Check Ignored Files

```powershell
git status --short
git check-ignore -v .venv/
git ls-files .venv __pycache__
```

git check-ignore identifies applicable ignore rules.

git ls-files identifies files already tracked by Git.

Adding a file to .gitignore does not automatically
remove it from Git if it is already tracked.

### 15.3 Confidential Files Accidentally Committed

If confidential data or credentials are committed:

- Stop further distribution.
- Notify the appropriate company or IT personnel.
- Revoke or rotate exposed credentials.
- Follow the approved repository remediation procedure.

Deleting a file in a later commit does not remove it
from earlier Git history.

Do not attempt unapproved history rewriting.

---

## 16. Application Verification and Testing

### 16.1 Basic Development Verification

Before committing significant changes:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

Review:

- Number of tests executed.
- Failed tests.
- Error messages.
- Unexpected skipped tests.

A result showing zero tests is not sufficient evidence
that the application is correct.

### 16.2 Engineering Calculation Verification

For changes affecting the user interface, compare
simulation results using identical input data before
and after the change.

For changes affecting calculation logic, verify against
the approved requirements and reference calculations.

Relevant verification items may include:

- PV generation.
- CHP generation.
- Electricity demand.
- Battery charging and discharging.
- Battery SOC limits.
- PCS capacity and efficiency.
- Electricity purchase and sale.
- Energy balance.
- Annual aggregated results.

The applicable calculation requirements should be
confirmed using the project's engineering specification.

### 16.3 Before Merging Into Main

Confirm that:

- The application starts successfully.
- Required tests have passed.
- Engineering calculations have been verified.
- Input and output behavior is acceptable.
- Documentation is updated.
- No confidential files are included.
- Changes have been reviewed.
- Known limitations are documented.

UI success alone does not validate engineering calculations.

---

## 17. Quick Command Reference

### 17.1 Daily Git Commands

| Command | Purpose |
|---|---|
| git status | Check branch and local changes |
| git diff | Review unstaged tracked changes |
| git diff --staged | Review staged changes |
| git add FILE | Stage a selected file |
| git add . | Stage all applicable changes |
| git commit -m "Message" | Save staged changes locally |
| git push | Upload local commits |
| git fetch origin | Retrieve remote history |
| git pull --ff-only | Safely update without an automatic merge commit |
| git log -1 --oneline | Display latest commit |
| git log --oneline -10 | Display recent history |
| git remote -v | Check remote repository URL |

### 7.1.1 Branch Naming Convention

Branch names should describe the purpose of the development
activity rather than only the application version.

UI stands for User Interface.

The current development branch is `ui-v0.2`.

Recommended naming conventions:

| Branch name | Purpose |
|---|---|
| main | Stable and verified application |
| ui-v0.2 | Current V0.2 user interface development |
| ui-v0.3 | Future UI improvements, if applicable |
| feature/NAME | Development of new functionality |
| fix/NAME | Correction of identified errors |
| docs/NAME | Documentation improvements |
| release/VERSION | Release preparation, if required |

Examples:

- feature/financial-analysis
- feature/chp-improvements
- feature/battery-optimization
- fix/soc-calculation
- docs/development-guide

These are naming examples, not existing branches.

Use branches to manage development activities and tags
to identify verified application versions.

Examples of version tags:

- v0.1
- v0.2
- v0.3

Create a new development branch from the appropriate
verified baseline before beginning a significant update.

Do not create unnecessary branches for every minor change.

Confirm the actual branch name using:

    git branch -a

Confirm the currently selected branch using:

    git branch --show-current

Branch names are not automatically updated when the
application version changes.

### 17.2 Branch Commands

| Command | Purpose |
|---|---|
| git branch | List local branches |
| git branch -r | List remote branches |
| git branch -a | List all known branches |
| git branch -vv | Check upstream connections |
| git branch --show-current | Display current branch |
| git switch main | Switch to stable branch |
| git switch ui-v0.2 | Switch to V0.2 branch |
| git switch -c BRANCH | Create and switch to new branch |
| git push -u origin BRANCH | Publish branch and configure upstream |
| git switch --track origin/BRANCH | Create local tracking branch |
| git branch -d BRANCH | Delete local branch safely |

### 17.3 Daily Python Commands

| Command | Purpose |
|---|---|
| py -3.13 --version | Verify installed Python |
| py -3.13 -m venv .venv | Create virtual environment |
| .\.venv\Scripts\Activate.ps1 | Activate in PowerShell |
| deactivate | Deactivate virtual environment |
| python -m pip list | List packages in selected environment |
| python -m pip install -r requirements.txt | Install dependencies |
| python -m pip check | Check dependency compatibility |
| python -m unittest discover -v | Run unit tests |
| python -m streamlit run app.py | Start application |

For commands using python directly, first ensure that
the correct virtual environment is active.

Otherwise, use:

```text
.\.venv\Scripts\python.exe
```

### 17.4 First-Time Branch Synchronization

Use when accessing an existing GitHub branch on a
computer for the first time.

Execute commands individually and review each result.

```powershell
git status
git fetch origin
git branch -a
git switch --track origin/ui-v0.2
git pull --ff-only
git status
```

Confirm that the branch name matches the actual
GitHub branch.

### 17.5 Routine Start-of-Day Workflow

```powershell
git status
git branch --show-current
git switch ui-v0.2
git pull --ff-only
```

Proceed only after confirming that local changes
have been safely handled.

### 17.6 Routine End-of-Day Workflow

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
git status
git diff
git add app.py
git diff --staged
git commit -m "Describe completed work"
git push
git status
```

Replace app.py with the actual files to be committed.

Replace the example commit message with a meaningful
description of the completed work.

---

## 18. Development Rules

1. Pull before starting development.
2. Confirm the current branch before editing.
3. Keep the stable branch protected from unverified changes.
4. Use separate branches for significant development tasks.
5. Commit meaningful and focused changes.
6. Review staged files before committing.
7. Push before moving to another computer.
8. Maintain a separate virtual environment on each computer.
9. Update requirements.txt when dependencies change.
10. Never upload confidential data or credentials.
11. Avoid destructive Git commands during routine work.
12. Test the application before releasing changes.
13. Verify engineering calculations independently of UI changes.
14. Maintain project documentation as development progresses.
15. Obtain company approval for repository hosting and
    network deployment.

---

## 19. Document Revision History

| Version | Date | Description |
|---|---|---|
| 1.0 | Initial version | Basic Git, VS Code, PowerShell and application operation |
| 1.1 | 2026-12-08 | Expanded Git configuration, branch management, multi-computer synchronization, troubleshooting, Python environment, VS Code and Streamlit operations |

Update this document whenever a useful and repeatable
development procedure is established.

## V0.3.2 architecture additions
`review_config.py` controls visibility and new user defaults; `review_ui.py` handles welcome, feedback and filenames; `template_exports.py` generates public blank formats; `metpv_exports.py` handles exact reference and snapshot outputs. `gps_profiles.py` retains one captured bundle only in the session. `generate_user_manual.py` regenerates the PDF from bilingual content. Use `build_release.py` for an offline ZIP only after acceptance. For cloud deployment see V0.3.2_UPDATE_GUIDE.md.

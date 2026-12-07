# Supply–Demand Simulation — Development Guide
Version 1.0 | Windows / PowerShell | Python 3.13

Use alongside ENVIRONMENT_SETUP.md. Repository: `04_Supply-Demand-Simulation`. Current home path: `D:\Pramod\00_MyCodes\04_Supply-Demand-Simulation`; office paths may differ.

## 1. Install and configure
1. Obtain company approval for GitHub and storage of company code. Use a restricted repository; never upload customer data or secrets without authorization.
2. Install Git for Windows from https://git-scm.com/downloads/win (include Git Credential Manager), Python 3.13 from https://www.python.org/downloads/ and VS Code from https://code.visualstudio.com/. Restart terminal. GitHub itself is a website; GitHub Desktop is optional.
3. Verify `git --version`, `py -3.13 --version`, `code --version`. Sign in to GitHub in your browser. Configure commit identity (replace examples with your approved identity):
```powershell
git config --global user.name "Your Name"
git config --global user.email "your-approved-email@example.com"
git config --global --list
```
4. For a new repository, create an approved private repository on GitHub. For this existing project, do not create another repository or run git init. Copy HTTPS URL from Code menu, navigate to parent directory, then run `git clone "ACTUAL_URL"` (replace ACTUAL_URL). Authenticate using browser prompt from Git Credential Manager; do not use account password as a Git token.
5. `cd 04_Supply-Demand-Simulation`, `code .`. Follow ENVIRONMENT_SETUP.md to create .venv and install dependencies. Select interpreter via Ctrl+Shift+P > Python: Select Interpreter > .venv.

## 2. PowerShell essentials
| Command | Meaning |
|---|---|
| `Get-Location` (pwd) | Current directory |
| `Get-ChildItem` (dir, ls) | List files |
| `cd ..` | Parent directory |
| `cd -` | Previous location in newer PowerShell; not reliable in 5.1 |
| `Push-Location "D:\path"` then `Pop-Location` | Visit a directory and return, including PowerShell 5.1 |
| `cd "D:\Pramod\00_MyCodes"` | Change directory/drive; quotes protect spaces |
| `cd ~` | Home directory |
| `mkdir docs` | Create directory |
| `code .` | Open current folder in VS Code |
| `cls` | Clear terminal |
| Tab / Up arrow | Complete path / previous command |
| Ctrl+C | Interrupt running command |

## 3. Git daily workflow
Before editing on any computer:
```powershell
git status
git branch --show-current
git remote -v
git pull --ff-only
```
If there are local changes, review and commit or deliberately stash them before pulling. If pull fails, stop and inspect rather than forcing it. If requirements changed, reinstall using project interpreter.

After editing:
```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
git status
git diff
git add app.py
git diff --staged
git commit -m "Update bilingual application header"
git push
```
Stage other intended files explicitly. On another computer, pull before editing. Unsaved, uncommitted and unpushed changes do not synchronize. Avoid editing the same files concurrently.

| Command | Purpose |
|---|---|
| `git status` | Working tree and branch status |
| `git diff` | Unstaged tracked changes |
| `git diff --staged` | Changes queued for commit |
| `git add FILE` | Stage selected file |
| `git restore --staged FILE` | Unstage without deleting edits |
| `git commit -m "Message"` | Save local snapshot |
| `git push` | Upload commits |
| `git fetch origin` | Download remote history without merging |
| `git pull --ff-only` | Update without creating a merge commit |
| `git log --oneline -10` | Recent commits |
| `git remote -v` | Inspect remote URLs |
| `git remote set-url origin ACTUAL_URL` | Change remote only if deliberately required |
| `git switch -c ui/v0.2` | Create and switch to development branch |
| `git push -u origin ui/v0.2` | Publish branch and set upstream |
| `git switch main` | Switch to main (verify actual branch name first) |
| `git tag v0.1` | Mark verified baseline commit, if not already tagged |
| `git push origin v0.1` | Publish baseline tag |

For V0.2, tag the correct baseline commit first, then work on ui/v0.2; merge via GitHub pull request after review. If conflicts arise, inspect VS Code merge editor, resolve and test; ask for help before destructive commands. Avoid reset --hard, clean -fd and force push in routine work.

## 4. VS Code essentials
Install Microsoft Python and Pylance; Python Debugger is useful if not installed automatically. Optional: Ruff for linting/formatting (agree settings before autoformat), GitLens for history. Built-in Git and Markdown preview are sufficient initially.

| Shortcut (Windows) | Action |
|---|---|
| Ctrl+Shift+P | Command palette |
| Ctrl+P | Open file by name |
| Ctrl+` | Toggle terminal |
| Ctrl+Shift+E | Explorer |
| Ctrl+Shift+G | Source Control |
| Ctrl+S | Save |
| Ctrl+F / Ctrl+H | Find / replace |
| Ctrl+Shift+F | Search project |
| Ctrl+/ | Toggle comment |
| F12 | Go to definition |
| Shift+F12 | Find references |
| F2 | Rename symbol |
| F5 / F9 | Debug / toggle breakpoint |
| Shift+Alt+F | Format document (review diff) |
| Ctrl+Shift+V | Markdown preview |

Source Control: review changes, click + to stage, enter commit message, Commit, then Push. Prefer explicit Pull and Push over Sync until comfortable.

## 5. Run and stop
Double-click START_SIMULATION.bat from repository root. Keep its console open. Stop with Ctrl+C (confirm if prompted), or close that dedicated console. Closing browser alone does not stop server. No activation needed. Streamlit typically offers rerun after saving app.py; use Always rerun if desired. Restart after changing theme/config, dependencies or if imported code changes are not picked up. Do not launch multiple instances accidentally.

## 6. Safety and verification
Keep .venv, __pycache__, secrets and confidential data out of Git. Check `git status --short`, `git check-ignore .venv/ __pycache__/`, and `git ls-files .venv __pycache__`. Do not overwrite existing .gitignore. Run unit tests and compare identical synthetic inputs before and after UI edits. UI success does not validate engineering calculations. For internal sharing, obtain IT approval before hosting or exposing network ports.

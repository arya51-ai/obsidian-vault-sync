---
lastSync: Thu Aug 13 2026 07:38:20 GMT+0100 (British Summer Time)
---
sync.py currently holds its configuration internally. I'd like to change this. A possible way is outlined below:

Create a ~/.obsidiann_vault_sync.conf that the user can edit as required
	 - Holds  all the parameters that rarely change (obsidian vault path, conversation folder etc)
	 
 In the conversation folder root create CLAUDE_PROJECTS.md.  This file is easily accessible to the user and can be edited as required. It contains references to the projects to be synced.

## CLAUDE_PROJECTS

- [x]  ~/.claude/projects/
- [ ] a disabled project
- [x] ~/src/workspaces/tkinyter-dev-stj/.claude/config/projects/
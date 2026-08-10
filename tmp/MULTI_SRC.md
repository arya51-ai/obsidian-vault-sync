Can you modify sync.py so that it can sync more than one project chat folder.

Currently I have the following chat folders that I'd like to sync with Obsidian.

    ~/.claude/projects/-Users-dad-src
    ~/.claude/projects/-Users-dad-src-workspaces-tkinyter-dev-stj
    ~/src/workspaces/tkinyter-dev-stj/.claude/config/projects/-workspaces-tkinyter-dev-stj

The mod involves removing SRC_DIR and replacing it with:

    CLAUDE_PROJECT_PATHS = [
        "~/.claude/projects/",
        "~/src/workspaces/tkinyter-dev-stj/.claude/config/projects/"
    ]

The modified sync.py will iterate over CLAUDE_PROJECT_PATHS and sync every project found.

    - MEM_SRC will need to be calculated for each project.h
    - The output to Obsidian will go to a subfolder of CONV_DIR with the project name. For example:

        CONV_DIR/Users-dad-src/
        CONV_DIR/workspaces-tkinyter-dev-stj/


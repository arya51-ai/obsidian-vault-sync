Can refactor the code to create a dataclass AppConfig in module config.py 

This class is a holder used to replace all the existing config values, eg:

  
    CONFIG = None
    CLAUDE_PROJECT_PATHS = None
    VAULT = None
    CONV_DIR = None
    MANIFEST = None
    FORMAT = None
    SELECTIVE_MODE = None
    VAULT_TAG = None
    COPILOT_DIR = None
    PROJECTS = None
    MISC = {"label": "Misc", "hub": None, "tag": "misc", "kw": []}

In config.py modify load_full_config() to return a AppConfig instance.

Finally, in config.py create a single instance of AppConfig

    APP_CONFIG = load_full_config()


Refactor the code to use APP_CONFIG
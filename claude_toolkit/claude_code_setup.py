class ClaudeCodeSetup:
    def __init__(self, workspace="/home/muroodb/coba-claude"):
        self.workspace = workspace
        self.config = {
            "model": "claude-opus-4-7",
            "permission_mode": "default",
            "max_context_tokens": 200000,
            "auto_summary": True,
        }

    def check_environment(self):
        checks = {
            "claude_code_version": "2.1.112.fbb",
            "platform": "linux",
            "shell": "bash",
            "git_repo": self._check_git(),
        }
        return checks

    def _check_git(self):
        import os
        return os.path.exists(".git")

    def get_config(self):
        return self.config.copy()

    def set_config(self, key, value):
        if key in self.config:
            self.config[key] = value
            return f"Updated {key} to {value}"
        return f"Unknown config key: {key}"

    def show_setup(self):
        result = ["--- Claude Code Setup ---"]
        result.append(f"Workspace: {self.workspace}")
        result.append("Configuration:")
        for key, value in self.config.items():
            result.append(f"  {key}: {value}")
        result.append("Environment:")
        for key, value in self.check_environment().items():
            result.append(f"  {key}: {value}")
        return "\n".join(result)
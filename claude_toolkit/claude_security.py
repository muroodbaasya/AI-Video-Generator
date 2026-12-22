import re

class ClaudeSecurity:
    def __init__(self, strict_mode=False):
        self.strict_mode = strict_mode
        self.violations = []

    def sanitize_input(self, data):
        if not isinstance(data, str):
            return data
        sanitized = re.sub(r"[<>'\"]", "", data)
        if self.strict_mode:
            sanitized = re.sub(r"[;|&`$(){}[\]]", "", sanitized)
        return sanitized

    def validate_path(self, path):
        dangerous = ["../", "..\\", "/etc/", "/root/", "~"]
        for danger in dangerous:
            if danger in path:
                self.violations.append(f"Path traversal attempt: {path}")
                return False
        return True

    def check_secret(self, value):
        secrets = ["password", "secret", "key", "token", "api_key"]
        return any(s in value.lower() for s in secrets)

    def scan_for_issues(self, content):
        issues = []
        if self.check_secret(content):
            issues.append("Potential secret detected!")
        if not self.validate_path(content):
            issues.append("Potential path traversal detected!")
        return issues

    def get_security_report(self):
        return {
            "mode": "strict" if self.strict_mode else "normal",
            "violations": self.violations.copy(),
            "status": "secure" if not self.violations else "issues_found"
        }
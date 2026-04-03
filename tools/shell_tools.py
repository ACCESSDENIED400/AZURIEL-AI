import subprocess


class ShellTools:
    BLOCKED_COMMANDS = [
        "rm -rf /", "format c:", "del /f /s /q",
        "mkfs", ":(){:|:&};:", "dd if=/dev/zero"
    ]

    @staticmethod
    def run(command, timeout=60, cwd=None):
        for blocked in ShellTools.BLOCKED_COMMANDS:
            if blocked in command.lower():
                return {
                    "success": False,
                    "error": f"Command blocked for safety: contains '{blocked}'"
                }

        try:
            result = subprocess.run(
                command, shell=True, capture_output=True,
                text=True, timeout=timeout, cwd=cwd
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "return_code": result.returncode,
                "command": command
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": f"Command timed out after {timeout}s"}
        except Exception as e:
            return {"success": False, "error": str(e)}

import subprocess
import tempfile
import os


class CodeExecutor:
    ALLOWED_LANGUAGES = {
        "python": {"ext": ".py", "cmd": ["python"]},
        "javascript": {"ext": ".js", "cmd": ["node"]},
        "bash": {"ext": ".sh", "cmd": ["bash"]},
    }

    @staticmethod
    def execute(code, language="python", timeout=30):
        lang = CodeExecutor.ALLOWED_LANGUAGES.get(language)
        if not lang:
            return {
                "success": False,
                "error": f"Unsupported language: {language}. Supported: {list(CodeExecutor.ALLOWED_LANGUAGES.keys())}"
            }

        try:
            with tempfile.NamedTemporaryFile(
                mode='w', suffix=lang["ext"], delete=False, encoding='utf-8'
            ) as f:
                f.write(code)
                temp_path = f.name

            result = subprocess.run(
                lang["cmd"] + [temp_path],
                capture_output=True, text=True, timeout=timeout,
                cwd=tempfile.gettempdir()
            )

            os.unlink(temp_path)

            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "return_code": result.returncode,
                "language": language
            }
        except subprocess.TimeoutExpired:
            os.unlink(temp_path)
            return {"success": False, "error": f"Execution timed out after {timeout}s"}
        except Exception as e:
            return {"success": False, "error": str(e)}

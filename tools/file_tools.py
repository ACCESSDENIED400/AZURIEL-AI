import os
import shutil


class FileTools:
    @staticmethod
    def read_file(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return {"success": True, "content": f.read(), "path": path}
        except Exception as e:
            return {"success": False, "error": str(e), "path": path}

    @staticmethod
    def write_file(path, content):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            return {"success": True, "path": path, "size": len(content)}
        except Exception as e:
            return {"success": False, "error": str(e), "path": path}

    @staticmethod
    def create_directory(path):
        try:
            os.makedirs(path, exist_ok=True)
            return {"success": True, "path": path}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def list_directory(path):
        try:
            items = []
            for item in os.listdir(path):
                full = os.path.join(path, item)
                items.append({
                    "name": item,
                    "type": "directory" if os.path.isdir(full) else "file",
                    "size": os.path.getsize(full) if os.path.isfile(full) else 0
                })
            return {"success": True, "items": items, "path": path}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def delete_file(path):
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            return {"success": True, "path": path}
        except Exception as e:
            return {"success": False, "error": str(e)}

    @staticmethod
    def search_files(directory, pattern):
        import glob
        try:
            matches = glob.glob(os.path.join(directory, "**", pattern), recursive=True)
            return {"success": True, "matches": matches}
        except Exception as e:
            return {"success": False, "error": str(e)}

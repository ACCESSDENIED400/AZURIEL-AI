import requests
import os
from database import DB


class Downloader:
    @staticmethod
    def download_file(url, save_dir="downloads", filename=None):
        try:
            os.makedirs(save_dir, exist_ok=True)

            response = requests.get(url, stream=True, timeout=60)
            response.raise_for_status()

            if not filename:
                filename = url.split("/")[-1].split("?")[0] or "downloaded_file"

            save_path = os.path.join(save_dir, filename)

            total_size = 0
            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    total_size += len(chunk)

            return {
                "success": True,
                "path": save_path,
                "filename": filename,
                "size_bytes": total_size,
                "url": url
            }
        except Exception as e:
            return {"success": False, "error": str(e), "url": url}

    @staticmethod
    def fetch_url(url, timeout=30):
        try:
            response = requests.get(url, timeout=timeout, headers={
                "User-Agent": "AZURIEL-AI/1.0"
            })
            return {
                "success": True,
                "status_code": response.status_code,
                "content": response.text[:10000],
                "url": url
            }
        except Exception as e:
            return {"success": False, "error": str(e), "url": url}

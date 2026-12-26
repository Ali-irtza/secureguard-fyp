import re
from urllib.parse import urlsplit
from fastapi import HTTPException

def parse_github_repository(value: str) -> tuple[str, str]:
    parsed = urlsplit(value.strip())
    if parsed.scheme != "https" or parsed.netloc != "github.com" or parsed.query or parsed.fragment:
        raise HTTPException(400, "Use an HTTPS GitHub repository URL: https://github.com/owner/repo")
    parts = parsed.path.rstrip("/").removesuffix(".git").strip("/").split("/")
    if len(parts) != 2 or not all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in {".", ".."} for part in parts):
        raise HTTPException(400, "Use a GitHub repository URL without extra path segments")
    return parts[0], parts[1]

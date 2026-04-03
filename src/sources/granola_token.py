import json
import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class GranolaTokens:
    access_token: str
    refresh_token: str


class GranolaTokenReader:
    """Reads Granola authentication tokens from the local desktop app installation."""
    
    def __init__(self):
        self.token_file_path = self._find_token_file()
    
    def _find_token_file(self) -> Optional[Path]:
        """Find the Granola token file based on the current platform."""
        system = platform.system().lower()
        
        if system == "darwin":  # macOS
            path = Path.home() / "Library/Application Support/Granola/supabase.json"
        elif system == "windows":
            appdata = os.getenv("APPDATA")
            if appdata:
                path = Path(appdata) / "Granola/supabase.json"
            else:
                return None
        else:
            # Linux or other platforms - try common locations
            path = Path.home() / ".config/Granola/supabase.json"
        
        return path if path.exists() else None
    
    def read_tokens(self) -> GranolaTokens:
        """Read and parse Granola tokens from the local file."""
        if not self.token_file_path:
            raise FileNotFoundError(
                "Granola app not found. Install Granola and log in, or set GRANOLA_TOKEN environment variable."
            )
        
        try:
            with open(self.token_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise ValueError(
                "Granola token file is corrupted. Try logging out and back into Granola."
            ) from e
        except FileNotFoundError as e:
            raise FileNotFoundError(
                "Granola app not found. Install Granola and log in, or set GRANOLA_TOKEN environment variable."
            ) from e
        
        workos_tokens_str = data.get("workos_tokens")
        if not workos_tokens_str:
            raise ValueError(
                "Not logged into Granola. Please open Granola and log in."
            )
        
        try:
            workos_tokens = json.loads(workos_tokens_str)
        except json.JSONDecodeError as e:
            raise ValueError(
                "Granola token data is malformed. Try logging out and back into Granola."
            ) from e
        
        access_token = workos_tokens.get("access_token")
        refresh_token = workos_tokens.get("refresh_token")
        
        if not access_token:
            raise ValueError(
                "Granola access token not found. Please open Granola and log in."
            )
        
        if not refresh_token:
            raise ValueError(
                "Granola refresh token not found. Please open Granola and log in."
            )
        
        return GranolaTokens(
            access_token=access_token,
            refresh_token=refresh_token
        )
    
    def get_token_file_path(self) -> Optional[Path]:
        """Get the path to the token file, if it exists."""
        return self.token_file_path


def get_granola_access_token() -> str:
    """Convenience function to get just the access token from local Granola installation."""
    reader = GranolaTokenReader()
    tokens = reader.read_tokens()
    return tokens.access_token
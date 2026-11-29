import re
import html
from typing import Tuple, List

# Patterns frequently used in prompt injection attempts
SUSPICIOUS_PROMPT_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|directives|rules)",
    r"disregard\s+(all\s+)?(previous|prior|above)\s+(instructions|directives|rules)",
    r"system\s*:\s*you\s+are",
    r"<\|im_start\|>",
    r"<\|im_end\|>",
    r"role\s*:\s*system",
    r"you\s+are\s+no\s+longer\s+an\s+ai",
    r"jailbreak",
    r"dan\s+mode",
]

def sanitize_text(text: str) -> str:
    """Strip dangerous characters and normalize whitespace."""
    if not text:
        return ""
    # Strip null bytes
    text = text.replace("\x00", "")
    # Normalize unicode and whitespace
    text = re.sub(r"[\r\n]{3,}", "\n\n", text)
    return text.strip()

def sanitize_html(text: str) -> str:
    """Escape HTML to prevent XSS."""
    return html.escape(text)

def check_prompt_injection(prompt: str) -> Tuple[bool, str]:
    """
    Scans user prompt for common adversarial prompt injection attacks.
    Returns (is_safe: bool, reason: str).
    """
    prompt_lower = prompt.lower()
    for pattern in SUSPICIOUS_PROMPT_PATTERNS:
        if re.search(pattern, prompt_lower):
            return False, f"Potential prompt injection detected matching pattern: {pattern}"
    return True, "Safe"

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAGIC_HEADERS = {
    ".pdf": b"%PDF",
    ".docx": b"PK\x03\x04",
}

def validate_file_security(filename: str, content: bytes, max_size_mb: int = 50) -> Tuple[bool, str]:
    """
    Validates file extension, size limit, and header signature.
    """
    import os
    _, ext = os.path.splitext(filename.lower())
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"File extension '{ext}' is not supported. Allowed: PDF, DOCX, TXT."
    
    max_bytes = max_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        return False, f"File exceeds maximum allowed size of {max_size_mb} MB."
    
    if ext in MAGIC_HEADERS:
        expected = MAGIC_HEADERS[ext]
        if not content.startswith(expected):
            return False, f"Invalid file header signature for {ext} file."
            
    return True, "File is valid"

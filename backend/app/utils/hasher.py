import hashlib
from typing import BinaryIO

def compute_file_sha256(file_obj: BinaryIO, chunk_size: int = 65536) -> str:
    """
    Computes SHA256 checksum of an uploaded file stream.
    Rewinds the file pointer to the beginning after computing.
    """
    sha256_hash = hashlib.sha256()
    file_obj.seek(0)
    while chunk := file_obj.read(chunk_size):
        sha256_hash.update(chunk)
    file_obj.seek(0)
    return sha256_hash.hexdigest()

def compute_string_sha256(content: str) -> str:
    """
    Computes SHA256 checksum of a string.
    """
    return hashlib.sha256(content.encode("utf-8")).hexdigest()

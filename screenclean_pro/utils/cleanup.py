"""Temporary file cleanup module for ScreenClean Pro.

Handles deletion of temporary files created during audio processing
to prevent disk space accumulation.
"""
import logging
import os
from pathlib import Path
from typing import List, Union

logger = logging.getLogger(__name__)


def cleanup_temp_files(
    file_paths: Union[str, Path, List[Union[str, Path]]],
    silent: bool = False
) -> List[str]:
    """Delete temporary files after processing.

    Args:
        file_paths: Single file path or list of file paths to delete.
        silent: If True, do not log warnings for missing files.

    Returns:
        List[str]: List of successfully deleted file paths.
    """
    if isinstance(file_paths, (str, Path)):
        file_paths = [file_paths]

    deleted = []

    for file_path in file_paths:
        file_path = Path(file_path)

        try:
            if file_path.exists():
                file_path.unlink()
                deleted.append(str(file_path))
                logger.info(f"Deleted temporary file: {file_path}")
            elif not silent:
                logger.warning(f"Temporary file not found for cleanup: {file_path}")
        except Exception as e:
            logger.error(f"Failed to delete {file_path}: {e}")

    return deleted


def cleanup_directory(
    directory: Union[str, Path],
    pattern: str = "*",
    max_age_seconds: float = None,
    exclude: List[str] = None
) -> int:
    """Clean up files in a directory matching a pattern.

    Args:
        directory: Directory to clean.
        pattern: Glob pattern to match files (default: "*" for all).
        max_age_seconds: Only delete files older than this many seconds.
        exclude: List of filenames to exclude from deletion.

    Returns:
        int: Number of files deleted.
    """
    directory = Path(directory)
    exclude = exclude or []
    deleted_count = 0

    if not directory.exists():
        logger.warning(f"Directory not found for cleanup: {directory}")
        return 0

    import time
    current_time = time.time()

    for file_path in directory.glob(pattern):
        if file_path.is_file() and file_path.name not in exclude:
            try:
                if max_age_seconds is not None:
                    file_age = current_time - file_path.stat().st_mtime
                    if file_age < max_age_seconds:
                        continue

                file_path.unlink()
                deleted_count += 1
                logger.info(f"Cleaned up: {file_path}")
            except Exception as e:
                logger.error(f"Failed to delete {file_path}: {e}")

    logger.info(f"Cleanup complete: {deleted_count} files removed from {directory}")
    return deleted_count

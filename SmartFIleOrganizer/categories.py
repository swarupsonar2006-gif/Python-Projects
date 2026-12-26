"""File categories used by the organizer.

This is a *module*: a plain .py file whose names (CATEGORIES, get_category, ...)
can be imported by other files.
"""

# category name -> list of file extensions that belong to it
CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".heic"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".md"],
    "Spreadsheets": [".xls", ".xlsx", ".csv", ".ods"],
    "Presentations": [".ppt", ".pptx", ".odp"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv"],
    "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Code": [".py", ".js", ".html", ".css", ".java", ".c", ".cpp", ".json", ".sql"],
    "Installers": [".exe", ".msi", ".apk", ".dmg"],
}

DEFAULT_CATEGORY = "Others"

# Flip the dictionary so lookups are instant:
#   {".jpg": "Images", ".png": "Images", ".pdf": "Documents", ...}
EXTENSION_MAP = {
    extension: category
    for category, extensions in CATEGORIES.items()
    for extension in extensions
}


def get_category(path):
    """Return the category name for a Path, based on its (lower-cased) extension."""
    return EXTENSION_MAP.get(path.suffix.lower(), DEFAULT_CATEGORY)

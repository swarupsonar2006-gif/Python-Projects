from pathlib import Path
folder = Path("messy"); folder.mkdir(exist_ok=True)
for name in ["photo1.jpg", "PHOTO2.JPG", "notes.txt", "report.pdf", "song.mp3", "setup.exe", "README", ".hidden"]:
    (folder / name).touch()      # touch() creates an empty file
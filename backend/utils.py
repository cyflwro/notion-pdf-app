import os
import datetime

def get_file_metadata(path):
    try:
        stat = os.stat(path)
        # On Mac/Linux, st_birthtime might not exist or be different. 
        # We rely on st_mtime for mod time.
        # st_ctime is metadata change time on Unix, creation time on Windows.
        # We'll try to find creation time best effort.
        
        created = stat.st_ctime
        if hasattr(stat, 'st_birthtime'):
            created = stat.st_birthtime
            
        create_ts = datetime.datetime.fromtimestamp(created)
        mod_ts = datetime.datetime.fromtimestamp(stat.st_mtime)
        
        # Format: 23-Mar-2025 1.31pm
        # standard %p gives AM/PM. We want lowercase.
        def fmt(dt):
            return dt.strftime(f'%d-%b-%Y %I.%M%p').lower()

        return {
            "created": fmt(create_ts),
            "modified": fmt(mod_ts)
        }
    except Exception:
        return {"created": "Unknown", "modified": "Unknown"}

def traverse_directory(root_path):
    """
    Traverses the directory and returns a recursive structure of files.
    """
    items = []
    try:
        # Sort by name to ensure consistent order
        for entry in sorted(os.scandir(root_path), key=lambda e: e.name.lower()):
            if entry.name.startswith('.'):
                continue
            
            if entry.is_dir():
                items.append({
                    "type": "directory",
                    "name": entry.name,
                    "path": entry.path,
                    "children": traverse_directory(entry.path)
                })
            elif entry.is_file():
                ext = os.path.splitext(entry.name)[1].lower()
                if ext in ['.md', '.csv']:
                    metadata = get_file_metadata(entry.path)
                    items.append({
                        "type": "file",
                        "name": entry.name,
                        "path": entry.path,
                        "extension": ext,
                        "created": metadata['created'],
                        "modified": metadata['modified']
                    })
    except PermissionError:
        pass # Skip folders we can't access
        
    return items

def count_files(structure):
    count = 0
    for item in structure:
        if item['type'] == 'file':
            count += 1
        elif item['type'] == 'directory':
            count += count_files(item['children'])
    return count

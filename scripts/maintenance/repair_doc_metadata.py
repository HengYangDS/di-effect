import os
import re
from pathlib import Path
from datetime import date

def repair_file(path: Path):
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check if Status already exists in the standard format
    if re.search(r'^\s*-\s*\*\*Status\*\*:', content, re.MULTILINE | re.IGNORECASE):
        return False
    
    # Find the first H1 heading
    h1_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
    if not h1_match:
        return False
    
    # Prepare metadata block
    rel_depth = len(path.relative_to(Path('docs')).parts) - 1
    rel_path = '../' * rel_depth + 'README.md'
    
    today = date.today().isoformat()
    metadata = [
        "",
        f"- **Status**: Active",
        f"- **Last Updated**: {today}",
        f"- **Reference map**: [Docs Index]({rel_path})",
        ""
    ]
    
    # Insert after H1
    lines = content.splitlines()
    h1_line_idx = -1
    for i, line in enumerate(lines):
        if line.startswith('# '):
            h1_line_idx = i
            break
    
    if h1_line_idx != -1:
        # Check if next line is already a list or separator to avoid double spacing
        insertion_point = h1_line_idx + 1
        new_lines = lines[:insertion_point] + metadata + lines[insertion_point:]
        new_content = '\n'.join(new_lines)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        return True
    return False

def main():
    docs_root = Path('docs')
    repaired_count = 0
    for root, dirs, files in os.walk(docs_root):
        if 'archive' in dirs:
            dirs.remove('archive')
        if '_generated' in dirs:
            dirs.remove('_generated')
            
        for file in files:
            if file.endswith('.md'):
                path = Path(root) / file
                if repair_file(path):
                    repaired_count += 1
                    print(f"Repaired: {path}")
    
    print(f"Total files repaired: {repaired_count}")

if __name__ == '__main__':
    main()

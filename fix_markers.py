import sys

def fix_file(path):
    try:
        with open(path, 'r') as f:
            lines = f.readlines()
        
        new_lines = []
        keeping = True
        for line in lines:
            if line.startswith('<<<<<<< HEAD'):
                keeping = False
            elif line.startswith('======='):
                keeping = True
            elif line.startswith('>>>>>>>'):
                continue
            elif keeping:
                new_lines.append(line)
                
        with open(path, 'w') as f:
            f.writelines(new_lines)
        print(f"Fixed {path}")
    except Exception as e:
        print(f"Error fixing {path}: {e}")

if __name__ == "__main__":
    for p in sys.argv[1:]:
        fix_file(p)

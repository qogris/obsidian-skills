import os
import re
from collections import defaultdict

wiki_dir = "."
md_files = []
for root, dirs, files in os.walk(wiki_dir):
    for file in files:
        if file.endswith('.md'):
            md_files.append(os.path.join(root, file))

file_map = {}
for path in md_files:
    basename = os.path.basename(path)[:-3]
    file_map[basename] = path

link_pattern = re.compile(r'\[\[(.*?)\]\]')
inbound_links = defaultdict(list)

for file_path in md_files:
    if 'raw/' in file_path:
        continue
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            matches = link_pattern.findall(content)
            for match in matches:
                target = match.split('|')[0].split('#')[0].strip()
                if not target:
                    continue
                target_clean = target[:-3] if target.endswith('.md') else target
                target_basename = os.path.basename(target_clean)
                
                if target_basename in file_map:
                    inbound_links[file_map[target_basename]].append(file_path)
    except Exception as e:
        pass

orphans = []
only_index_orphans = []

for basename, path in file_map.items():
    if 'notes/concepts/' in path or 'notes/entities/' in path:
        links = inbound_links[path]
        if len(links) == 0:
            orphans.append(basename)
        else:
            # Check if it's ONLY linked by index.md
            non_index_links = [l for l in links if not l.endswith('index.md')]
            if len(non_index_links) == 0:
                only_index_orphans.append(basename)

print(f"Completely Orphaned count: {len(orphans)}")
if orphans:
    for o in orphans: print("  -", o)

print(f"\nLinked ONLY by index.md count: {len(only_index_orphans)}")
if only_index_orphans:
    for o in only_index_orphans: print("  -", o)


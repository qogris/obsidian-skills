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

print(f"Total MD files: {len(md_files)}")
print(f"Total Concepts/Entities: {sum(1 for path in file_map.values() if 'notes/concepts/' in path or 'notes/entities/' in path)}")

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
for basename, path in file_map.items():
    if 'notes/concepts/' in path or 'notes/entities/' in path:
        if len(inbound_links[path]) == 0:
            orphans.append(basename)

print(f"Orphans count: {len(orphans)}")
if orphans:
    print(orphans[:5])

normalized_names = defaultdict(list)
for basename, path in file_map.items():
    if 'notes/concepts/' in path or 'notes/entities/' in path:
        norm = re.sub(r'[\s\-_]', '', basename.lower())
        normalized_names[norm].append(basename)

redundant = {k: v for k, v in normalized_names.items() if len(v) > 1}
print(f"Redundant count: {len(redundant)}")
for k, v in redundant.items():
    print(k, v)

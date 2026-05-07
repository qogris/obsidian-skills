import os
import re

wiki_dir = "."
md_files = []
for root, dirs, files in os.walk(wiki_dir):
    if '.obsidian' in root or 'raw' in root:
        continue
    for file in files:
        if file.endswith('.md'):
            md_files.append(os.path.join(root, file))

file_map = {}
alias_map = {}
alias_pattern = re.compile(r'aliases:\s*\[(.*?)\]')

for path in md_files:
    basename = os.path.basename(path)[:-3]
    file_map[basename] = path
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
            if content.startswith('---'):
                parts = content.split('---', 2)
                if len(parts) >= 3:
                    fm_text = parts[1]
                    match = alias_pattern.search(fm_text)
                    if match:
                        aliases_str = match.group(1)
                        aliases = [a.strip().strip('"').strip("'") for a in aliases_str.split(',')]
                        for alias in aliases:
                            if alias:
                                alias_map[alias] = path
    except:
        pass

link_pattern = re.compile(r'\[\[(.*?)\]\]')
broken_links = []

for file_path in md_files:
    if 'Inbox' in file_path:
        continue
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            content_no_code = re.sub(r'```.*?```', '', content, flags=re.DOTALL)
            content_no_code = re.sub(r'`[^`]*`', '', content_no_code)
            matches = link_pattern.findall(content_no_code)
            for match in matches:
                target = match.split('|')[0].split('#')[0].strip()
                if not target:
                    continue
                target_clean = target
                if target_clean.endswith('.md'):
                    target_clean = target_clean[:-3]
                target_basename = os.path.basename(target_clean)
                
                found = False
                if target_basename in file_map or target in alias_map or target_basename in alias_map:
                    found = True
                else:
                    full_path = os.path.join(wiki_dir, target_clean + '.md')
                    if os.path.exists(full_path):
                        found = True
                    else:
                        rel_path = os.path.join(os.path.dirname(file_path), target_clean + '.md')
                        if os.path.exists(rel_path):
                            found = True
                
                if not found:
                    broken_links.append((file_path, target, match))
    except:
        pass

def normalize(name):
    return re.sub(r'[\s\-_]', '', name.lower())

all_names = {normalize(k): k for k in file_map.keys()}
for a in alias_map.keys():
    all_names[normalize(a)] = a

print("=== Potential Matches ===")
for src, target, original_match in broken_links:
    norm_target = normalize(os.path.basename(target))
    if norm_target in all_names:
        print(f"Match found for {target}: {all_names[norm_target]} (Original: {original_match}) in {src}")
    else:
        print(f"No match for {target} in {src}")


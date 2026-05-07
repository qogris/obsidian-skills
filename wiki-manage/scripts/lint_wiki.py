import os
import re
from collections import defaultdict

wiki_dir = "."
md_files = []
# Find files to lint (exclude .obsidian, raw, Inbox)
for root, dirs, files in os.walk(wiki_dir):
    if '.obsidian' in root or 'raw' in root or 'Inbox' in root:
        continue
    for file in files:
        if file.endswith('.md'):
            md_files.append(os.path.join(root, file))

# Map filename without extension to its path
file_map = {}
# Map aliases to their path
alias_map = {}

alias_pattern = re.compile(r'aliases:\s*\[(.*?)\]')

# Also walk raw/ and figures/ to populate file_map so we can link to them
for root, dirs, files in os.walk(wiki_dir):
    if '.obsidian' in root:
        continue
    for file in files:
        path = os.path.join(root, file)
        basename = os.path.basename(path)
        
        # remove .md if it has it
        if basename.endswith('.md'):
            file_map[basename[:-3]] = path
        else:
            file_map[basename] = path

        # For md files, try to parse aliases
        if path.endswith('.md'):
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
            except Exception as e:
                pass

link_pattern = re.compile(r'\[\[(.*?)\]\]')

inbound_links = defaultdict(list)
broken_links = []

for file_path in md_files:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
            # Remove code blocks
            content_no_code = re.sub(r'```.*?```', '', content, flags=re.DOTALL)
            # Remove inline code
            content_no_code = re.sub(r'`[^`]*`', '', content_no_code)
            matches = link_pattern.findall(content_no_code)

            for match in matches:
                # Handle alias in link [[target|display]]
                target = match.split('|')[0]
                # Handle heading [[target#heading]]
                target = target.split('#')[0]
                target = target.strip()
                
                if not target:
                    continue
                
                # In Obsidian, links can be just the filename, or a path.
                target_clean = target
                if target_clean.endswith('.md'):
                    target_clean = target_clean[:-3]
                
                # Extract basename if it's a path
                target_basename = os.path.basename(target_clean)
                
                found = False
                # Direct match
                if target_basename in file_map:
                    inbound_links[file_map[target_basename]].append(file_path)
                    found = True
                elif target in alias_map:
                    inbound_links[alias_map[target]].append(file_path)
                    found = True
                elif target_basename in alias_map:
                    inbound_links[alias_map[target_basename]].append(file_path)
                    found = True
                elif target in file_map: # Full path or image name
                    inbound_links[file_map[target]].append(file_path)
                    found = True
                else:
                    # Check if it's a full path relative to root
                    full_path = os.path.join(wiki_dir, target_clean + '.md')
                    if os.path.exists(full_path):
                        inbound_links[full_path].append(file_path)
                        found = True
                    else:
                        # Check relative to current file
                        rel_path = os.path.join(os.path.dirname(file_path), target_clean + '.md')
                        if os.path.exists(rel_path):
                            inbound_links[rel_path].append(file_path)
                            found = True
                
                # Special check for images/pdfs that might be fully specified
                if not found and '.' in target:
                    full_path = os.path.join(wiki_dir, target)
                    if os.path.exists(full_path):
                        inbound_links[full_path].append(file_path)
                        found = True
                    else:
                        rel_path = os.path.join(os.path.dirname(file_path), target)
                        if os.path.exists(rel_path):
                            inbound_links[rel_path].append(file_path)
                            found = True
                            
                if not found:
                    broken_links.append((file_path, target))
    except Exception as e:
        print(f"Error reading {file_path}: {e}")

# Orphans in notes/concepts and notes/entities
orphans = []
for basename, path in file_map.items():
    if 'notes/concepts/' in path or 'notes/entities/' in path:
        if len(inbound_links[path]) == 0:
            orphans.append(path)

# Potential redundant concepts/entities
normalized_names = defaultdict(list)
for basename, path in file_map.items():
    if 'notes/concepts/' in path or 'notes/entities/' in path:
        norm = re.sub(r'[\s\-_]', '', basename.lower())
        normalized_names[norm].append(basename)

redundant = {k: v for k, v in normalized_names.items() if len(v) > 1}

print("=== Broken Links (Alias-Aware) ===")
for source, target in broken_links:
    print(f"Source: {source} -> Broken Target: {target}")

print("\n=== Orphan Pages (Concepts/Entities) ===")
for orphan in orphans:
    # Check if index.md links to it (already checked in inbound_links)
    print(orphan)

print("\n=== Redundant Concepts/Entities ===")
for norm, names in redundant.items():
    print(f"Normalized '{norm}': {names}")

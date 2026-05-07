import os
import re

raw_dir = "raw"
summaries_dir = "notes/summaries"

# Get all raw files
raw_files = set()
for root, _, files in os.walk(raw_dir):
    for file in files:
        if not file.startswith('.') and not 'assets' in root:
            filepath = os.path.join(root, file).replace('\\', '/')
            raw_files.add(filepath)

# Get all sources from summaries
sources_in_summaries = set()
for root, _, files in os.walk(summaries_dir):
    for file in files:
        if file.endswith('.md'):
            filepath = os.path.join(root, file)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if content.startswith('---'):
                        parts = content.split('---', 2)
                        if len(parts) >= 3:
                            fm_text = parts[1]
                            # Find anything like "raw/..." or raw/... in the frontmatter
                            matches = re.findall(r'raw/[^"\'\n\]]+', fm_text)
                            for match in matches:
                                sources_in_summaries.add(match.strip())
            except Exception as e:
                pass

missing = []
for raw_file in raw_files:
    if raw_file not in sources_in_summaries:
        missing.append(raw_file)

print("Raw files not referenced in any summary's sources:")
for m in missing:
    print(m)

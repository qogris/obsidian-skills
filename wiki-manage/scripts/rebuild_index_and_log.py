import os
import re

# 1. Rebuild log.md
log_file = 'log.md'
with open(log_file, 'r', encoding='utf-8') as f:
    log_content = f.read()

entries = []
lines = log_content.split('\n')
current_entry = None

for line in lines:
    match_bullet = re.match(r'^- \*\*(\d{4}-\d{2}-\d{2})\*\*: (.*)', line)
    match_header = re.match(r'^## \[(\d{4}-\d{2}-\d{2})\] (.*)', line)
    
    if match_bullet:
        if current_entry:
            entries.append(current_entry)
        date = match_bullet.group(1)
        title = match_bullet.group(2)
        if title.strip() == "":
            title = "Updates"
        current_entry = {
            'date': date,
            'title': title,
            'lines': []
        }
    elif match_header:
        if current_entry:
            entries.append(current_entry)
        date = match_header.group(1)
        title = match_header.group(2)
        if title.strip() == "":
            title = "Updates"
        current_entry = {
            'date': date,
            'title': title,
            'lines': []
        }
    else:
        if current_entry:
            if line.strip() != "" or current_entry['lines']:
                clean_line = line
                if line.startswith('    - '):
                    clean_line = '- ' + line[6:]
                elif line.startswith('  - '):
                    clean_line = '- ' + line[4:]
                current_entry['lines'].append(clean_line)

if current_entry:
    entries.append(current_entry)

# Sort entries descending
entries.sort(key=lambda x: x['date'], reverse=True)

with open(log_file, 'w', encoding='utf-8') as f:
    for entry in entries:
        f.write(f"## [{entry['date']}] {entry['title']}\n")
        # remove trailing empty lines
        while entry['lines'] and entry['lines'][-1].strip() == '':
            entry['lines'].pop()
        for line in entry['lines']:
            f.write(line + '\n')
        f.write('\n')

print("log.md rebuilt.")

# 2. Rebuild index.md

def get_frontmatter(filepath):
    fm = {}
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            if content.startswith('---'):
                parts = content.split('---', 2)
                if len(parts) >= 3:
                    fm_text = parts[1]
                    for line in fm_text.split('\n'):
                        if line.startswith('created:'):
                            fm['created'] = line.split(':', 1)[1].strip()
                        elif line.startswith('aliases:'):
                            # simple extraction
                            match = re.search(r'\[(.*?)\]', line)
                            if match:
                                aliases = [a.strip().strip("'").strip('"') for a in match.group(1).split(',')]
                                aliases = [a for a in aliases if a]
                                fm['aliases'] = aliases
    except:
        pass
    return fm

def get_title(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith('# '):
                    return line[2:].strip()
    except:
        pass
    return os.path.basename(filepath)[:-3]

def scan_dir(subdir):
    items = []
    base_path = os.path.join('notes', subdir)
    if not os.path.exists(base_path):
        return items
    for f in os.listdir(base_path):
        if f.endswith('.md'):
            filepath = os.path.join(base_path, f)
            fm = get_frontmatter(filepath)
            basename = f[:-3]
            
            # Decide display name
            display_name = get_title(filepath)
            if fm and 'aliases' in fm and isinstance(fm['aliases'], list) and fm['aliases']:
                display_name = fm['aliases'][0]
            elif display_name == basename:
                # Replace underscores with spaces
                display_name = basename.replace('_', ' ')
            
            created = fm.get('created', '') if fm else ''
            items.append({
                'link': f"[[notes/{subdir}/{basename}|{display_name}]]",
                'display': display_name,
                'created': created,
                'basename': basename
            })
    return items

summaries = scan_dir('summaries')
syntheses = scan_dir('syntheses')
entities = scan_dir('entities')
concepts = scan_dir('concepts')

# Sort
summaries.sort(key=lambda x: (x['created'], x['display']))
syntheses.sort(key=lambda x: (x['created'], x['display']))
entities.sort(key=lambda x: x['basename'].lower())
concepts.sort(key=lambda x: x['basename'].lower())

with open('index.md', 'w', encoding='utf-8') as f:
    f.write("# Wiki Index\n\n")
    f.write("This is the content-oriented catalog of the LLM Wiki.\n\n")
    
    f.write("## Summaries\n")
    for item in summaries:
        if item['created']:
            f.write(f"- {item['link']} ({item['created']})\n")
        else:
            f.write(f"- {item['link']}\n")
    f.write("\n")
    
    f.write("## Syntheses\n")
    for item in syntheses:
        if item['created']:
            f.write(f"- {item['link']} ({item['created']})\n")
        else:
            f.write(f"- {item['link']}\n")
    f.write("\n")

    f.write("## Entities\n")
    for item in entities:
        f.write(f"- {item['link']}\n")
    f.write("\n")

    f.write("## Concepts\n")
    for item in concepts:
        f.write(f"- {item['link']}\n")

print("index.md rebuilt.")

import os
from difflib import SequenceMatcher

wiki_dir = "."
md_files = []
for root, dirs, files in os.walk(wiki_dir):
    for file in files:
        if file.endswith('.md'):
            if 'notes/concepts/' in root or 'notes/entities/' in root:
                md_files.append(file[:-3])

def similar(a, b):
    return SequenceMatcher(None, a, b).ratio()

redundant = []
for i in range(len(md_files)):
    for j in range(i+1, len(md_files)):
        a = md_files[i]
        b = md_files[j]
        # remove spaces, underscores, hyphens and lower case
        a_norm = a.lower().replace(' ', '').replace('_', '').replace('-', '')
        b_norm = b.lower().replace(' ', '').replace('_', '').replace('-', '')
        if a_norm == b_norm:
            redundant.append((a, b, 'Exact Match (normalized)'))
        elif similar(a_norm, b_norm) > 0.85:
            redundant.append((a, b, f'Similar: {similar(a_norm, b_norm):.2f}'))

for r in redundant:
    print(r)

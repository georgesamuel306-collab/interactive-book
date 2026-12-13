"""Word-level integrity check: every source word must appear in the rendered PDF text.
(pdftotext reorders Arabic runs, so order cannot be compared reliably; this checks presence.)"""
import json, glob, re, subprocess, unicodedata
M = json.load(open(glob.glob('/home/claude/work/p2/EducationalBook/workspace/extracted/DOC_001*/document_model.json')[0]))
def norm(s):
    s = unicodedata.normalize('NFKC', s)
    s = re.sub(r'[\u064B-\u065F\u0670\u0640\u200e\u200f\u202a-\u202e]', '', s)
    s = re.sub('[أإآٱ]', 'ا', s)
    s = s.replace('ة', 'ه').replace('ى', 'ي').replace('ؤ', 'و').replace('ئ', 'ي').replace('ء', '')
    return s
def words(s): return [w for w in re.findall(r'[\u0600-\u06FFA-Za-z0-9]+', norm(s))]
src = []
for e in M['elements']:
    if e['type'] == 'table':
        for row in e['cells']:
            for c in row: src.append(c['text'])
    else:
        src.append(e.get('text', ''))
src_words = set(w for s in src for w in words(s))
for t in ['A', 'B', 'C']:
    pdf = subprocess.run(['pdftotext', '-raw', f'proto_{t}.pdf', '-'], capture_output=True, text=True).stdout
    pdf_words = set(words(pdf))
    missing = sorted(src_words - pdf_words)
    print(f'{t}: source words={len(src_words)} missing={len(missing)} {missing[:8]}')

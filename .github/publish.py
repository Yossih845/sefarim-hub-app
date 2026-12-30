"""Checks books.csv and shelves.csv and writes bookcase.sqlite, the list the tablet reads. Names and links only, never the words of a sefer.
python3 .github/publish.py          check and write
python3 .github/publish.py grow     first add the seforim that are new at Kvius"""
import csv, glob, hashlib, io, json, os, re, sqlite3, sys, urllib.request, zlib
from PIL import Image

COLUMNS = 'name shelf volume opens group show binding photo id other_names'.split()
BINDINGS = 'wine brown green blue black purple tan teal mixed'.split()
KVIUS = 'https://kvius.com'
# How a sefer at HebrewBooks is opened, from its number there. If their addresses change, change only this line: every tablet follows.
# This is the form they publish for opening a sefer at a page (developers.hebrewbooks.org/content/books). They ask for nothing added to it, and no zeros in front.
HEBREWBOOKS = 'https://hebrewbooks.org/pdfpager.aspx?req={id}&pgnum=1'
# Kvius's sections: the shelf and the heading for a new sefer. Anything else, their modern authors above all, is left out.
NEW = {('Mussar', 'Rishonim'): ('mussar', 'מוסר'), ('Mussar', 'Acharonim'): ('mussar', 'מוסר'),
       ('Midrash', 'Midrash Rabbah'): ('mussar', 'מדרש רבה'), ('Midrash', 'Midrash Aggadah'): ('mussar', 'מדרשים'), ('Midrash', 'Midrash Halachah'): ('mussar', 'מדרשים'),
       ('Halacha', 'Rishonim'): ('halacha', 'ראשונים'), ('Halacha', 'Acharonim'): ('halacha', 'אחרונים'), ('Halacha', 'Sifrei HaMitzvos'): ('halacha', 'ספרי המצוות'),
       ('Chassidus', 'Early Chassidus'): ('chassidus', 'ראשוני החסידות'), ('Chassidus', 'Chassidic Rebbes'): ('chassidus', 'אדמו״רים'),
       ('Chassidus', 'Chabad'): ('chassidus', 'חב״ד'), ('Chassidus', 'Breslov'): ('chassidus', 'ברסלב'),
       ('Teshuvos', 'Geonim'): ('teshuvos', 'גאונים'), ('Teshuvos', 'Rishonim'): ('teshuvos', 'ראשונים'), ('Teshuvos', 'Acharonim'): ('shut', 'אחרונים'),
       ('Machshava', 'Rishonim'): ('machshava', 'ראשונים'), ('Machshava', 'Maharal'): ('machshava', 'מהר״ל'), ('Kabbalah', 'The Arizal'): ('kabbalah', 'כתבי האריז״ל')}
problems = []

def table(name, columns, needed):
    try: text = open(name, encoding='utf-8-sig').read()
    except UnicodeDecodeError: sys.exit(f'{name} is not saved as UTF-8. In Excel choose "CSV UTF-8".')
    lines = csv.reader(io.StringIO(text))
    head = [h.strip().lower() for h in next(lines, [])]
    for c in needed:
        if c not in head: sys.exit(f'{name}: the first line must name the columns, and "{c}" is missing. The columns are: {",".join(columns)}')
    out = []
    for cells in lines:
        cells = [c.strip() for c in cells]
        if not any(cells): continue
        if len(cells) > len(head):
            problems.append(f'{name} line {lines.line_num} ({cells[0]}): too many commas. A name with a comma in it needs "quotes" around it.'); continue
        row = dict.fromkeys(columns, ''); row.update(zip(head, cells)); row['at'] = f'{name} line {lines.line_num} ({row["name"] or "no name"})'
        out.append(row)
    return out

def yes(row):
    v = row['show'].lower()
    if v not in ('', 'yes', 'no'): problems.append(f'{row["at"]}: show must be yes or no, not "{row["show"]}"')
    return v != 'no'

def hebrewbooks(opens):
    """The number of a sefer at HebrewBooks, from hebrewbooks:1344 or from any link to it that someone pasted."""
    m = re.fullmatch(r'hebrewbooks:\s*(\d+)', opens) or re.match(r'https?://(?:\w+\.)?hebrewbooks\.org/(?:(\d+)(?=[/?#]|$)|pdfpager\.aspx\?(?:.*&)?req=(\d+))', opens)
    return int(next(g for g in m.groups() if g)) if m else None

def binding(row, empty):
    v = row['binding'].lower() or empty
    if v and v not in BINDINGS: problems.append(f'{row["at"]}: there is no binding "{v}". Choose one of: {", ".join(BINDINGS)}')
    return v

def photo(row):
    """The cover, made small enough for the tablet."""
    if not row['photo']: return None
    path = os.path.join('covers', os.path.basename(row['photo']))
    if not os.path.exists(path): problems.append(f'{row["at"]}: there is no photo "{path}". Upload it there first; capital letters count.'); return None
    try:
        from PIL import ImageOps
        im = ImageOps.exif_transpose(Image.open(path)).convert('RGB'); im.thumbnail((600, 800)); out = io.BytesIO(); im.save(out, 'JPEG', quality=84); return out.getvalue()
    except Exception: problems.append(f'{row["at"]}: "{path}" is not a picture this can read. Use JPG or PNG.')

def grow():
    known = set(open('known.txt').read().split())
    try:
        ask = urllib.request.Request(KVIUS + '/data/places.json', headers={'User-Agent': 'sefarim-hub'})
        there = json.load(urllib.request.urlopen(ask, timeout=60))
        there = there if isinstance(there, list) else there['places']
        new = [x for x in there if KVIUS + x['href'] not in known]
    except Exception as e: print('::warning::Kvius\'s list could not be read this time:', e); return
    if len(new) > 100: print(f'::warning::{len(new)} new addresses at Kvius: their list has changed, so nothing was added.'); return
    text = open('books.csv', encoding='utf-8-sig').read(); out = io.StringIO(); w = csv.writer(out, lineterminator='\n')
    head = [h.strip().lower() for h in text.split('\n', 1)[0].split(',')]
    for x in new:
        place = NEW.get((x.get('lib'), x.get('sub')))
        if KVIUS + x['href'] + ',' in text: continue # someone added it by hand
        if place:
            row = {'name': x['he'].strip(), 'shelf': place[0], 'opens': KVIUS + x['href'], 'group': place[1], 'show': 'yes'}
            w.writerow([row.get(h, '') for h in head]); print('New on the shelf:', row['name'])
        else: print('New at Kvius, left out:', x.get('lib'), x.get('sub'), x.get('he'))
    if out.getvalue(): open('books.csv', 'w', encoding='utf8').write(text.rstrip('\n') + '\n' + out.getvalue())
    if new: open('known.txt', 'w').write('\n'.join(sorted(known | {KVIUS + x['href'] for x in new})) + '\n')

def publish():
    shelves = []; books = []; ids = {}; names = set()
    for r in table('shelves.csv', ['name', 'shelf', 'binding', 'show'], ['name', 'shelf']):
        if not r['name'] or not r['shelf']: problems.append(f'{r["at"]}: a shelf needs a name and a short English word in "shelf"')
        elif r['shelf'] in names: problems.append(f'{r["at"]}: there are two shelves "{r["shelf"]}"')
        names.add(r['shelf'])
        b = binding(r, 'wine')
        if yes(r): shelves.append((r['shelf'], r['name'], b, len(shelves)))
    for r in table('books.csv', COLUMNS, ['name', 'shelf', 'opens']):
        shown = yes(r)
        number = hebrewbooks(r['opens'])
        if number: r['opens'] = HEBREWBOOKS.format(id=number); r['id'] = r['id'] or f'hebrewbooks-{number}'
        elif 'hebrewbooks' in r['opens'].lower(): problems.append(f'{r["at"]}: for HebrewBooks write hebrewbooks: and the number of the sefer there, such as hebrewbooks:1344'); continue
        if not r['name']: problems.append(f'{r["at"]}: the name is empty')
        if r['shelf'] not in names: problems.append(f'{r["at"]}: there is no shelf "{r["shelf"]}" in shelves.csv')
        if not re.match(r'https://[^\s/]+\.[^\s/]+|sefaria:\S|sefer:(chumash|mishnayos|gemara)/\S', r['opens']):
            problems.append(f'{r["at"]}: "opens" must be a link that starts with https://, or hebrewbooks: and a number')
        if len(r['volume']) > 40: problems.append(f'{r["at"]}: "volume" is the short name on the back of the volume, and this is too long')
        site = re.match(r'https://(?:www\.)?sefaria\.org(?:\.il)?/([^?#]+)', r['opens'])
        if site: r['opens'] = 'sefaria:' + urllib.request.unquote(site[1]).replace('_', ' ') # straight to the text, on our own page
        i = r['id'] or re.sub(r'[^a-z0-9]+', '-', r['opens'].lower().replace(KVIUS, '').split(':', 1)[-1]).strip('-')
        if i in ids: problems.append(f'{r["at"]}: the same id "{i}" is on {ids[i]}. Is this sefer in the list twice?')
        ids[i] = r['at']
        b = binding(r, ''); p = photo(r)
        if shown: books.append((i, r['name'], r['other_names'], r['shelf'], r['group'], b, p, r['opens'], r['volume'], len(books), number))
    # Our own list of what is on which page. At Kvius the page is the number behind the address of the sefer. The app opens there
    # since 1.8; it does not yet at HebrewBooks, whose address for a page is the link above with the page as pgnum.
    sections = []; shown = {b[0] for b in books}
    for r in table('sections.csv', ['book', 'name', 'page'], ['book', 'name', 'page']):
        if r['book'] not in ids: problems.append(f'{r["at"]}: there is no sefer with the id "{r["book"]}" in books.csv')
        if not r['name']: problems.append(f'{r["at"]}: the name is empty')
        if not re.fullmatch(r'[1-9]\d{0,4}', r['page']): problems.append(f'{r["at"]}: "page" must be the number of the page at the owner'); continue
        if r['book'] in shown: sections.append((r['book'], r['name'], int(r['page']), len(sections)))
    # The lists of the other seforim, one file for each, named by its id: parts/<id>.csv.
    parts = []
    for file in sorted(glob.glob('parts/*.csv') + glob.glob('parts/sefaria/*.csv')):
        i = os.path.basename(file)[:-4]; lines = []; at_sefaria = '/sefaria/' in file
        if i not in ids: problems.append(f'{file}: there is no sefer with the id "{i}" in books.csv')
        for r in table(file, ['part', 'name', 'page'], ['name', 'page']):
            if not r['name']: problems.append(f'{r["at"]}: the name is empty')
            elif at_sefaria and not re.fullmatch(r"[A-Z][^|<>]{2,200}", r['page']): problems.append(f'{r["at"]}: "page" must be the address of the piece at Sefaria, such as Ramban on Genesis 6:9')
            elif not at_sefaria and not re.fullmatch(r'[1-9]\d{0,4}', r['page']): problems.append(f'{r["at"]}: "page" must be the number of the page at the owner')
            else: lines.append('\t'.join(re.sub(r'\s+', ' ', r[k]) for k in ('part', 'name', 'page')))
        if i in shown and lines: parts.append((i, '\n'.join(lines)))
    # The title page of a printed edition (שער בלאט), for the seforim that open as type: a link to the scan at HebrewBooks.
    titles = []; have = set()
    for r in table('titlepages.csv', ['name', 'book', 'opens'], ['book', 'opens']):
        number = hebrewbooks(r['opens'])
        if r['book'] not in ids: problems.append(f'{r["at"]}: there is no sefer with the id "{r["book"]}" in books.csv')
        elif r['book'] in have: problems.append(f'{r["at"]}: this sefer has two title pages')
        elif not number: problems.append(f'{r["at"]}: "opens" must be hebrewbooks: and the number of the sefer there, such as hebrewbooks:1344')
        elif r['book'] in shown: titles.append((r['book'], HEBREWBOOKS.format(id=number)))
        have.add(r['book'])
    if not problems and len(books) < 100: problems.append(f'Only {len(books)} seforim are left in the list. Was something deleted by mistake?')
    if problems:
        for p in problems[:30]: print('::error::' + p)
        sys.exit('Nothing was published. The tablet keeps the last good list.')
    content = hashlib.sha256(repr((shelves, books, sections, parts, titles)).encode()).hexdigest()[:16]
    try: old = json.load(open('bookcase.json'))
    except Exception: old = {}
    if old.get('content') == content and os.path.exists('bookcase.sqlite'): print('Nothing changed on the shelves.'); return
    if os.path.exists('bookcase.sqlite'): os.remove('bookcase.sqlite')
    db = sqlite3.connect('bookcase.sqlite')
    db.executescript('''PRAGMA user_version = 1;
        CREATE TABLE shelves (id TEXT PRIMARY KEY, name TEXT NOT NULL, binding TEXT NOT NULL, place INTEGER NOT NULL);
        CREATE TABLE books (id TEXT PRIMARY KEY, name TEXT NOT NULL, other_names TEXT NOT NULL, shelf TEXT NOT NULL, heading TEXT NOT NULL,
            binding TEXT NOT NULL, photo BLOB, opens TEXT NOT NULL, volume TEXT NOT NULL, place INTEGER NOT NULL,
            hebrewbooks INTEGER); -- its number at HebrewBooks, where it is from there
        CREATE TABLE sections (book TEXT NOT NULL REFERENCES books(id), name TEXT NOT NULL, page INTEGER NOT NULL, place INTEGER NOT NULL);
        CREATE TABLE typed_sections (book TEXT NOT NULL REFERENCES books(id), name TEXT NOT NULL, page INTEGER NOT NULL, place INTEGER NOT NULL);
        CREATE TABLE parts (book TEXT PRIMARY KEY REFERENCES books(id), list BLOB NOT NULL); -- lines of part, name, page with tabs between them, made small (zlib)
        CREATE TABLE title_pages (book TEXT PRIMARY KEY REFERENCES books(id), opens TEXT NOT NULL); -- read since 1.12''')
    db.executemany('INSERT INTO shelves VALUES (?,?,?,?)', shelves); db.executemany('INSERT INTO books VALUES (?,?,?,?,?,?,?,?,?,?,?)', books)
    typed = {b[0] for b in books if b[7].startswith('sefaria:')}
    db.executemany('INSERT INTO sections VALUES (?,?,?,?)', [s for s in sections if s[0] not in typed])
    # Apart from the others: version 1.8 takes every page for one at Kvius. From 1.8.1 on the app reads both.
    db.executemany('INSERT INTO typed_sections VALUES (?,?,?,?)', [s for s in sections if s[0] in typed])
    db.executemany('INSERT INTO parts VALUES (?,?)', [(i, zlib.compress(text.encode(), 9)) for i, text in parts])
    db.executemany('INSERT INTO title_pages VALUES (?,?)', titles)
    db.commit(); db.execute('VACUUM'); db.close()
    file = open('bookcase.sqlite', 'rb').read()
    json.dump({'content': content, 'sha256': hashlib.sha256(file).hexdigest(), 'size': len(file), 'books': len(books)}, open('bookcase.json', 'w'))
    print(f'Published: {len(books)} seforim on {len(shelves)} shelves.')

if 'grow' in sys.argv: grow()
publish()

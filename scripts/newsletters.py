from datetime import date
from hashlib import sha256
from html import escape as esc
from pathlib import Path
from urllib.parse import quote
import re
from markdown_it import MarkdownIt

root = Path(__file__).resolve().parents[1]
folder = root / 'newsletters'
page = root / 'newsletter.html'
template = page.read_text(encoding='utf8')
site = 'https://www.redcondicionautistaandalucia.org/'
sitemap = root / 'sitemap.xml'
xml = re.sub(r' *<url><loc>[^<]+/edicion-[a-f0-9]+\.html</loc></url>\n?', '', sitemap.read_text(encoding='utf8'))
md = MarkdownIt('commonmark', {'html': False, 'breaks': True})
groups = {}
for path in sorted(folder.iterdir()):
    ext = path.suffix.lower()
    if path.is_file() and not path.is_symlink() and ext in {'.pdf','.txt','.md'} and path.stem.lower() != 'readme' and not path.name.startswith('.'):
        groups.setdefault(path.stem, {})[ext] = path

def edition(stem, files):
    match = re.fullmatch(r'(\d{4}-\d{2}-\d{2})(?:[ _-]+(.*))?', stem)
    try:
        day = date.fromisoformat(match[1]) if match else None
    except ValueError:
        day = None
    title = re.sub('[_-]+',' ',(match[2] or '') if day else stem).strip()
    body = ''
    for ext in ('.md','.txt'):
        if ext not in files:
            continue
        raw = files[ext].read_bytes()
        try:
            content = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            content = raw.decode('cp1252',errors='replace')
        content = content.replace('\r\n','\n').replace('\r','\n').strip()
        if not content:
            continue
        first, _, rest = content.partition('\n')
        if ext == '.md':
            if first.startswith('# ') and first[2:].strip():
                title, content = first[2:].strip(), rest
            tokens = md.parse(content)
            for t in tokens:
                if t.tag == 'h1':
                    t.tag = 'h2'
                for child in t.children or []:
                    if child.type in ('image','link_open'):
                        attr = 'src' if child.type == 'image' else 'href'
                        url = child.attrGet(attr) or ''
                        if not re.match(r'^(?:[a-zA-Z][\w+.-]*:|/|#)',url):
                            child.attrSet(attr,'newsletters/'+url)
            body = md.renderer.render(tokens,md.options,{})
        else:
            if not title and rest.strip() and len(first)<120:
                title, content = first.strip(), rest.strip()
            body = '<div class="plain">'+esc(content)+'</div>'
        break
    if not body and '.pdf' not in files:
        return None
    title = esc(title or 'Newsletter semanal')
    filename = 'edicion-'+sha256(stem.encode()).hexdigest()[:16]+'.html'
    months = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()
    stamp = f'<time datetime="{day}">{day.day} de {months[day.month-1]} de {day.year}</time>' if day else ''
    download = ''
    if '.pdf' in files:
        url = 'newsletters/'+quote(files['.pdf'].name)
        download = f'<a class="newsletter-download" href="{url}" download>Descargar PDF</a>'
        body += f'<div class="pdf"><h2>Documento original</h2><p><a href="{url}" target="_blank" rel="noopener">Abrir PDF en otra pestaña</a> · {download}</p><iframe loading="lazy" src="{url}" title="PDF de {title}"></iframe></div>'
    header = template.split('<main>')[0]
    header = re.sub('<title>.*?</title>',lambda _:f'<title>{title} | RED Condición Autista Andalucía</title>',header)
    header = header.replace(site+'newsletter.html',site+filename).replace('aria-current="page"','')
    header = re.sub('<meta name="description".*?>',lambda _:f'<meta name="description" content="{title}. Newsletter de RED Condición Autista Andalucía.">',header)
    article = f'<main class="container issue"><a class="newsletter-download" href="newsletter.html">Todas las newsletters</a><article><header>{stamp}<h1>{title}</h1></header>{body}</article></main>'
    (root/filename).write_text(header+article+template.split('</main>',1)[1],encoding='utf8')
    card = f'<li class="newsletter-item">{stamp}<h3>{title}</h3><div class="newsletter-actions"><a class="newsletter-button" href="{filename}" aria-label="Leer {title}">Leer en la web</a>{download}</div></li>'
    return day or date.min, filename, card

items = sorted(filter(None,(edition(k,v) for k,v in groups.items())),reverse=True)
start,end = '<!-- NEWSLETTER_LIST_START -->','<!-- NEWSLETTER_LIST_END -->'
before, tail = template.split(start)
_,after = tail.split(end)
listing = '<ul class="newsletter-list">'+''.join(row[2] for row in items)+'</ul>' if items else '<div class="newsletter-empty">Todavía no se ha publicado ninguna edición.</div>'
page.write_text(before+start+listing+end+after,encoding='utf8')
links = ''.join(f'  <url><loc>{site}{row[1]}</loc></url>\n' for row in items)
sitemap.write_text(xml.replace('</urlset>',links+'</urlset>'),encoding='utf8')
print('Ediciones generadas:',len(items))

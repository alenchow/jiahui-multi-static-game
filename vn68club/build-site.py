# -*- coding: utf-8 -*-
"""Build the VN68 static pages from read-only article DOCX sources."""
from pathlib import Path
from zipfile import ZipFile
from html import escape
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent
ARTICLE_DIR = ROOT / 'articles'
ASSET_DIR = ROOT / 'assets'
HEADER = (ROOT / 'templates/header.html').read_text(encoding='utf-8')
FOOTER = (ROOT / 'templates/footer.html').read_text(encoding='utf-8')

PAGES = [
    ('index.html', 'home', 'TRANG CHỦ', 'vn68.docx'),
    ('game-bai.html', 'game-bai', 'Game Bài', 'game-bai.docx'),
    ('long-ho.html', 'long-ho', 'Long Hổ', 'long-ho.docx'),
    ('ban-ca.html', 'ban-ca', 'Bắn Cá', 'ban-ca.docx'),
    ('tai-vn68.html', 'tai-vn68', 'TẢI APP', 'tai-vn68.docx'),
    ('vn68-apk.html', 'vn68-apk', 'APK', 'vn68-apk.docx'),
    ('dang-ky.html', 'dang-ky', 'ĐĂNG KÝ', 'dang-ky.docx'),
    ('dang-nhap.html', 'dang-nhap', 'ĐĂNG NHẬP', 'dang-nhap.docx'),
]

UPDATED_DATES = {
    'home': '2026-03-23',
    'game-bai': '2026-04-17',
    'ban-ca': '2026-06-02',
    'long-ho': '2026-07-11',
    'vn68-apk': '2026-08-20',
    'tai-vn68': '2026-05-22',
    'dang-ky': '2026-09-13',
    'dang-nhap': '2026-10-02',
}

NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'rel': 'http://schemas.openxmlformats.org/package/2006/relationships',
}
W_VAL = '{%s}val' % NS['w']
R_ID = '{%s}id' % NS['r']


def paragraph_text(p):
    return ''.join(t.text or '' for t in p.findall('.//w:t', NS)).strip()


def inline_html(p, relationships):
    """Render Word runs and hyperlinks while retaining inline formatting."""
    output = []
    for child in p:
        if child.tag == '{%s}pPr' % NS['w']:
            continue
        linked = child.tag == '{%s}hyperlink' % NS['w']
        pieces = []
        runs = child.findall('w:r', NS) if linked else ([child] if child.tag == '{%s}r' % NS['w'] else [])
        for run in runs:
            text = ''.join((node.text or '') for node in run.findall('.//w:t', NS))
            tabs = len(run.findall('.//w:tab', NS))
            breaks = len(run.findall('.//w:br', NS))
            if not text and not tabs and not breaks:
                continue
            text = escape(text, quote=False) + ('&#9;' * tabs) + ('<br>' * breaks)
            props = run.find('w:rPr', NS)
            if props is not None:
                if props.find('w:b', NS) is not None:
                    text = '<strong>' + text + '</strong>'
                if props.find('w:i', NS) is not None:
                    text = '<em>' + text + '</em>'
                if props.find('w:u', NS) is not None:
                    text = '<u>' + text + '</u>'
                if props.find('w:strike', NS) is not None:
                    text = '<s>' + text + '</s>'
            pieces.append(text)
        content = ''.join(pieces)
        if linked and content.strip():
            rel_id = child.get(R_ID)
            target = relationships.get(rel_id, '') if rel_id else ''
            anchor = child.get('{%s}anchor' % NS['w'])
            href = target or ('#' + anchor if anchor else '')
            if href:
                href = normalized_internal_url(href)
                content = '<a href="' + escape(href, quote=True) + '">' + content + '</a>'
        output.append(content)
    return ''.join(output)


def normalized_internal_url(url):
    """Normalize internal page links to the site's published routes."""
    routes = {
        'https://vn68club.it.com/': 'https://vn68club.it.com/',
        'https://vn68club.it.com/game-bai/': 'https://vn68club.it.com/game-bai',
        'https://vn68club.it.com/game-bai': 'https://vn68club.it.com/game-bai',
        'https://vn68club.it.com/ban-ca/': 'https://vn68club.it.com/ban-ca',
        'https://vn68club.it.com/ban-ca': 'https://vn68club.it.com/ban-ca',
        'https://vn68club.it.com/long-ho/': 'https://vn68club.it.com/long-ho',
        'https://vn68club.it.com/long-ho': 'https://vn68club.it.com/long-ho',
        'https://vn68club.it.com/vn68-apk/': 'https://vn68club.it.com/vn68-apk',
        'https://vn68club.it.com/vn68-apk': 'https://vn68club.it.com/vn68-apk',
        'https://vn68club.it.com/tai-vn68/': 'https://vn68club.it.com/tai-vn68',
        'https://vn68club.it.com/tai-vn68': 'https://vn68club.it.com/tai-vn68',
        'https://vn68club.it.com/dang-ky/': 'https://vn68club.it.com/dang-ky',
        'https://vn68club.it.com/dang-ky': 'https://vn68club.it.com/dang-ky',
        'https://vn68club.it.com/dang-nhap/': 'https://vn68club.it.com/dang-nhap',
        'https://vn68club.it.com/dang-nhap': 'https://vn68club.it.com/dang-nhap',
        'https://vn68club.it.com/giftcode-vn68/': 'https://vn68club.it.com/dang-ky#dieu-kien-nhan-68k',
        'https://vn68club.it.com/giftcode-vn68': 'https://vn68club.it.com/dang-ky#dieu-kien-nhan-68k',
        'https://vn68club.it.com/dang-ky#dieu-kien-nhan-68k': 'https://vn68club.it.com/dang-ky#dieu-kien-nhan-68k',
    }
    return routes.get(url, url)


def read_docx(path):
    """Read OOXML text and paragraph styles without writing to the source DOCX."""
    with ZipFile(path) as docx:
        root = ET.fromstring(docx.read('word/document.xml'))
        rel_name = 'word/_rels/document.xml.rels'
        relationships = {}
        if rel_name in docx.namelist():
            rel_root = ET.fromstring(docx.read(rel_name))
            relationships = {rel.get('Id'): rel.get('Target', '')
                             for rel in rel_root.findall('rel:Relationship', NS)}
    body = root.find('w:body', NS)
    rows = []
    for p in body.findall('w:p', NS):
        text = paragraph_text(p)
        if not text:
            continue
        style_node = p.find('w:pPr/w:pStyle', NS)
        style = style_node.get(W_VAL, '') if style_node is not None else ''
        is_list = p.find('w:pPr/w:numPr', NS) is not None
        ppr = p.find('w:pPr', NS)
        indent = ppr.find('w:ind', NS) if ppr is not None else None
        quote_indent = False
        if indent is not None and not is_list:
            quote_indent = any(int(indent.get('{%s}%s' % (NS['w'], key), '0')) > 0
                               for key in ('left', 'right', 'start', 'end'))
        is_quote = (not is_list and (quote_indent or 'quote' in style.casefold()))
        rows.append({'text': text, 'html': inline_html(p, relationships),
                     'style': style, 'list': is_list, 'quote': is_quote})
    marker = next((i for i, row in enumerate(rows)
                   if '正文' in row['text'] and '----' in row['text']), None)
    if marker is None:
        raise ValueError(f'正文分隔标记缺失：{path.name}')
    return rows[:marker], rows[marker + 1:]


def field_value(lines, aliases):
    alias_re = re.compile(r'^(?:' + '|'.join(aliases) + r')\b', re.I)
    for i, line in enumerate(lines):
        if not alias_re.match(line.strip()):
            continue
        match = re.match(r'^[^:：]+\s*[:：]\s*(.*)$', line.strip())
        if match and match.group(1).strip():
            return match.group(1).strip()
        # Labels such as "ALT · 59 字符" store their value in the next paragraph.
        for candidate in lines[i + 1:i + 3]:
            value = candidate.strip()
            if value and not re.match(r'^(复制|Copy\b|建议位置|图片\s*[123])', value, re.I):
                return value
    return ''


def read_metadata(rows, source):
    texts = [row['text'] for row in rows]
    title = ''
    description = ''
    for i, text in enumerate(texts):
        mt = re.match(r'^title\s*[:：]\s*(.*)$', text, re.I)
        if mt and mt.group(1).strip():
            title = mt.group(1).strip()
            break
    for i, text in enumerate(texts):
        md = re.match(r'^description\s*[:：]\s*(.*)$', text, re.I)
        if md:
            description = md.group(1).strip()
            if not description and i + 1 < len(texts):
                description = texts[i + 1].strip()
            break
    if not title or not description:
        raise ValueError(f'缺少 title 或 description：{source.name}')

    blocks = []
    active = None
    for text in texts:
        if re.match(r'^[【\[]?图片\s*[123]', text):
            if active:
                blocks.append(active)
            active = [text]
        elif active is not None:
            active.append(text)
    if active:
        blocks.append(active)

    images = []
    for block in blocks:
        filename = field_value(block, [r'Filename', r'文件名'])
        alt = field_value(block, [r'ALT', r'Alt'])
        image_title = field_value(block, [r'TITLE', r'Title'])
        subject = field_value(block, [r'THEME', r'Topic', r'主题'])
        location = next((x for x in block if x.strip().startswith('建议位置')), '')
        filename = Path(filename.strip().strip('"“”')).name
        # One source filename has a duplicated dot; resolve it to the corresponding asset.
        filename = re.sub(r'\.{2,}', '.', filename)
        if not filename:
            raise ValueError(f'图片元数据缺少文件名：{source.name}')
        if not alt:
            alt = subject or image_title
        if not image_title:
            image_title = subject or alt
        if not subject:
            subject = alt or image_title
        images.append({
            'src': filename,
            'alt': alt,
            'title': image_title,
            'subject': subject,
            'location': location,
        })
    if len(images) != 3:
        raise ValueError(f'{source.name} 应含 3 组图片 SEO 信息，实际 {len(images)} 组')
    for img in images:
        if not (ASSET_DIR / img['src']).is_file():
            raise FileNotFoundError(f"{source.name} 引用的图片不存在：assets/{img['src']}")
    return title, description, images


def heading_from_location(location):
    patterns = [r'【([^】]+)】', r'\[([^\]]+)\]', r'「([^」]+)」', r'『([^』]+)』']
    for pattern in patterns:
        found = re.search(pattern, location)
        if found:
            return found.group(1).strip()
    return ''


def normalized(value):
    return re.sub(r'[^\w]', '', value.casefold(), flags=re.UNICODE)


def article_elements(body_rows, images, source):
    elements = []
    for row in body_rows:
        text, style = row['text'], row['style'].lower()
        if style == 'heading1':
            tag = 'h1'
        elif style == 'heading2':
            tag = 'h2'
        elif style == 'heading3':
            tag = 'h3'
        elif not elements:
            # The homepage article's title is plain styled in the source DOCX.
            tag = 'h1'
        elif row['list']:
            tag = 'li'
        else:
            tag = 'p'
        elements.append({'tag': tag, 'text': text, 'html': row['html'],
                         'list': row['list'], 'quote': row['quote']})

    if not elements or not any(e['tag'] == 'h1' for e in elements):
        raise ValueError(f'正文缺少 H1 标题：{source.name}')
    if sum(e['tag'] == 'h1' for e in elements) != 1:
        raise ValueError(f'正文必须恰有一个 H1：{source.name}')

    # Turn the document's final FAQ section into native, keyboard-accessible disclosures.
    faq_heading = next((i for i, e in enumerate(elements)
                        if e['tag'] == 'h2' and 'câu hỏi thường gặp' in e['text'].casefold()), None)
    faqs = []
    if faq_heading is not None:
        faq_end = next((i for i in range(faq_heading + 1, len(elements))
                        if elements[i]['tag'] == 'h2'), len(elements))
        i = faq_heading + 1
        while i < faq_end:
            item = elements[i]
            is_question = (item['tag'] == 'h3' or
                           (item['tag'] == 'p' and item['text'].rstrip().endswith('?')))
            next_idx = i + 1
            if not is_question or next_idx >= faq_end or elements[next_idx]['tag'] != 'p':
                i += 1
                continue
            question = elements[i]
            answer = elements[next_idx]
            question['faq'] = True
            question['answer_html'] = answer['html']
            question['answer_text'] = answer['text']
            question['question_text'] = question['text']
            answer['skip'] = True
            faqs.append({'question': question['question_text'], 'answer': question['answer_text']})
            i += 2

    h2_positions = [i for i, e in enumerate(elements) if e['tag'] == 'h2']
    image_positions = []
    # Image one is specified beneath the introduction: just before the first H2.
    image_positions.append(h2_positions[0] if h2_positions else 1)
    for index, img in enumerate(images[1:], start=1):
        target = heading_from_location(img['location'])
        target_norm = normalized(target)
        position = None
        if target_norm:
            for i, element in enumerate(elements):
                if element['tag'] == 'h2':
                    heading_norm = normalized(element['text'])
                    if target_norm in heading_norm or heading_norm in target_norm:
                        position = i + 1
                        break
        if position is None:
            # Keep the source's image order if a suggested heading is not exact.
            target_idx = min(index * 2, max(0, len(h2_positions) - 1))
            position = h2_positions[target_idx] + 1 if h2_positions else len(elements)
            print(f'WARN: {source.name} 图片{index + 1}位置未精确匹配，使用顺序回退')
        image_positions.append(position)

    additions = {}
    for image, pos in zip(images, image_positions):
        additions.setdefault(pos, []).append(
            f'<figure class="article-figure"><img class="article-image" src="assets/{escape(image["src"], quote=True)}" '
            f'alt="{escape(image["alt"], quote=True)}" title="{escape(image["title"], quote=True)}" '
            f'loading="lazy" decoding="async"><figcaption>{escape(image["subject"])}</figcaption></figure>'
        )

    html = []
    list_open = False
    for i in range(len(elements) + 1):
        for img_html in additions.get(i, []):
            if list_open:
                html.append('</ul>')
                list_open = False
            html.append(img_html)
        if i == len(elements):
            break
        element = elements[i]
        if element.get('skip'):
            continue
        tag, text, rendered = element['tag'], element['text'], element['html']
        is_list, is_quote = element['list'], element['quote']
        if is_list and tag == 'li':
            if not list_open:
                html.append('<ul class="article-list">')
                list_open = True
            html.append(f'<li>{rendered}</li>')
        else:
            if list_open:
                html.append('</ul>')
                list_open = False
            if is_quote:
                html.append(f'<blockquote class="docx-quote"><p>{rendered}</p></blockquote>')
            elif element.get('faq'):
                html.append('<details class="faq-item"><summary>' + rendered +
                            '</summary><div class="faq-answer"><p>' +
                            element['answer_html'] + '</p></div></details>')
            elif tag == 'p' and not any(item.startswith('<p class="lead">') for item in html):
                html.append(f'<p class="lead">{rendered}</p>')
            elif (tag == 'h2' and source.name == 'dang-ky.docx' and
                  'đăng ký vn68 nhận 68k' in text.casefold()):
                html.append(f'<h2 id="dieu-kien-nhan-68k">{rendered}</h2>')
            else:
                html.append(f'<{tag}>{rendered}</{tag}>')
    if list_open:
        html.append('</ul>')
    return ''.join(html), faqs


def make_page(page):
    filename, key, label, docx_name = page
    updated_date = UPDATED_DATES[key]
    updated_datetime = updated_date + 'T00:00:00+07:00'
    source = ARTICLE_DIR / docx_name
    meta_rows, body_rows = read_docx(source)
    title, description, images = read_metadata(meta_rows, source)
    article_html, faqs = article_elements(body_rows, images, source)
    featured_image = images[0]
    featured_image_url = 'https://vn68club.it.com/assets/' + featured_image['src']
    crumb = '' if key == 'home' else (
        '<nav class="breadcrumbs wrap" aria-label="Breadcrumb"><a href="https://vn68club.it.com/">Trang chủ</a>'
        '<span aria-hidden="true">›</span><span aria-current="page">' + escape(label) + '</span></nav>'
    )
    hero = ''
    preload = ''
    if key == 'home':
        hero = ('<section class="hero" aria-label="VN68"><img src="assets/banner.webp" '
                'alt="Banner VN68" title="Banner VN68" '
                'fetchpriority="high" decoding="async"></section>'
                '<div class="hero-actions wrap">'
                '<a class="download-btn android" href="https://app.adjust.com/1y6wcysf?redirect=https%3A%2F%2Fvn68casino.com%2Fapp%2Fapk%2FVN68-release.apk" rel="nofollow">Tải xuống Android</a>'
                '<a class="download-btn ios" href="https://vn68casino.com/app/h5/lp.html" rel="nofollow">Tải xuống iOS</a>'
                '</div>')
        preload = '<link rel="preload" as="image" href="assets/banner.webp" type="image/webp" fetchpriority="high">'
    body = HEADER + hero + crumb + f'<main class="wrap content"><article>{article_html}</article></main>' + FOOTER
    canonical = 'https://vn68club.it.com/' if filename == 'index.html' else 'https://vn68club.it.com/' + filename.removesuffix('.html')
    schema = {
        '@context': 'https://schema.org',
        '@type': 'WebPage',
        'name': title,
        'description': description,
        'url': canonical,
        'inLanguage': 'vi',
        'dateModified': updated_datetime,
        'primaryImageOfPage': {
            '@type': 'ImageObject',
            'url': featured_image_url,
            'width': 800,
            'height': 400,
        },
        'isPartOf': {'@type': 'WebSite', 'name': 'VN68 Club', 'url': 'https://vn68club.it.com/'},
    }
    faq_schema = ''
    if faqs:
        faq_schema = '<script type="application/ld+json">' + json.dumps({
            '@context': 'https://schema.org',
            '@type': 'FAQPage',
            'mainEntity': [{
                '@type': 'Question', 'name': faq['question'],
                'acceptedAnswer': {'@type': 'Answer', 'text': faq['answer']},
            } for faq in faqs],
        }, ensure_ascii=False, separators=(',', ':')) + '</script>'
    og_type = 'website' if key == 'home' else 'article'
    html = f'''<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#170d0d">
  <meta name="robots" content="index,follow,max-snippet:-1,max-video-preview:-1,max-image-preview:large">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description, quote=True)}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:locale" content="vi_VN">
  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="VN68 Club">
  <meta property="og:title" content="{escape(title, quote=True)}">
  <meta property="og:description" content="{escape(description, quote=True)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:updated_time" content="{updated_datetime}">
  <meta property="article:modified_time" content="{updated_datetime}">
  <meta property="og:image" content="{featured_image_url}">
  <meta property="og:image:secure_url" content="{featured_image_url}">
  <meta property="og:image:width" content="800">
  <meta property="og:image:height" content="400">
  <meta property="og:image:alt" content="{escape(featured_image['alt'], quote=True)}">
  <meta property="og:image:type" content="image/webp">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(title, quote=True)}">
  <meta name="twitter:description" content="{escape(description, quote=True)}">
  <meta name="twitter:image" content="{featured_image_url}">
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False, separators=(',', ':'))}</script>
  {faq_schema}
  {preload}
  <link rel="icon" href="assets/favicon-48x48.webp" type="image/webp">
  <link rel="stylesheet" href="assets/site.css">
  <script src="assets/site.js" defer></script>
</head>
<body data-page="{key}">
{body}
</body>
</html>
'''
    (ROOT / filename).write_text(html, encoding='utf-8')


for page in PAGES:
    make_page(page)

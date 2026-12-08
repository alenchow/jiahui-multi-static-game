"""Render article HTML from the body and metadata in articles/*.docx.

The DOCX files are read-only inputs. Content before the "第N篇正文" marker
provides page SEO and image metadata; only content after that marker is rendered
inside the article element.
"""

from html import escape
from pathlib import Path
import json
import re
from urllib.parse import urlsplit

from docx import Document
from docx.oxml.ns import qn


BASE = Path(__file__).resolve().parent
PAIRS = [
    ("index.html", "188cm.docx"),
    ("tai-188cm.html", "tai-188cm.docx"),
    ("dang-ky.html", "dang-ky.docx"),
    ("game-bai.html", "game-bai.docx"),
    ("tai-xiu.html", "tai-xiu.docx"),
    ("long-ho.html", "long-ho.docx"),
]
INTERNAL_PAGE_FILES = {
    "/": "index.html",
    "/index": "index.html",
    "/index.html": "index.html",
    "/tai-188cm": "tai-188cm.html",
    "/tai-188cm/": "tai-188cm.html",
    "/tai-188cm.html": "tai-188cm.html",
    "/dang-ky": "dang-ky.html",
    "/dang-ky/": "dang-ky.html",
    "/dang-ky.html": "dang-ky.html",
    "/game-bai": "game-bai.html",
    "/game-bai/": "game-bai.html",
    "/game-bai.html": "game-bai.html",
    "/tai-xiu": "tai-xiu.html",
    "/tai-xiu/": "tai-xiu.html",
    "/tai-xiu.html": "tai-xiu.html",
    "/long-ho": "long-ho.html",
    "/long-ho/": "long-ho.html",
    "/long-ho.html": "long-ho.html",
}


def compact(text):
    return " ".join(text.split())


def map_link_target(target):
    parts = urlsplit(target)
    hostname = (parts.hostname or "").lower()
    path = parts.path or "index.html"
    if hostname in {"188cm.it.com", "www.188cm.it.com"}:
        mapped = INTERNAL_PAGE_FILES.get(path)
        if mapped:
            return mapped + (("?" + parts.query) if parts.query else "") + (("#" + parts.fragment) if parts.fragment else "")
    return target


def xml_text_and_html(element, part):
    text_parts = []
    html_parts = []
    field = None

    def get_run_text(run):
        pieces = []
        for node in run.iter():
            node_tag = node.tag.rsplit("}", 1)[-1]
            if node_tag == "t" and node.text:
                pieces.append(node.text)
            elif node_tag == "tab":
                pieces.append("\t")
            elif node_tag in {"br", "cr"}:
                pieces.append("\n")
        return "".join(pieces)

    for child in element.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "r":
            field_char = child.find(".//" + qn("w:fldChar"))
            instr = child.find(".//" + qn("w:instrText"))
            if field_char is not None:
                field_type = field_char.get(qn("w:fldCharType"))
                if field_type == "begin":
                    field = {"target": "", "result": False, "text": []}
                elif field_type == "separate" and field is not None:
                    field["result"] = True
                elif field_type == "end" and field is not None:
                    value = "".join(field["text"])
                    if field["target"] and value.strip():
                        target = map_link_target(field["target"])
                        html_parts.append(f'<a href="{escape(target, quote=True)}">{escape(value).replace(chr(10), "<br>")}</a>')
                    else:
                        html_parts.append(escape(value).replace("\n", "<br>"))
                    text_parts.append(value)
                    field = None
                continue
            if instr is not None:
                if field is not None:
                    match = re.search(r'HYPERLINK\s+"([^"]+)"', instr.text or "", flags=re.I)
                    if match:
                        field["target"] = match.group(1)
                continue
            value = get_run_text(child)
            if field is not None and field["result"]:
                field["text"].append(value)
                continue
            text_parts.append(value)
            html_parts.append(escape(value).replace("\n", "<br>"))
        elif tag == "hyperlink":
            link_text, link_html = xml_text_and_html(child, part)
            rel_id = child.get(qn("r:id"))
            anchor = child.get(qn("w:anchor"))
            relation = part.rels.get(rel_id) if rel_id else None
            target = relation.target_ref if relation else ("#" + anchor if anchor else "")
            target = map_link_target(target)
            text_parts.append(link_text)
            if target:
                html_parts.append(f'<a href="{escape(target, quote=True)}">{link_html}</a>')
            else:
                html_parts.append(link_html)
        elif tag == "customXml":
            value, rendered = xml_text_and_html(child, part)
            text_parts.append(value)
            html_parts.append(rendered)
    return "".join(text_parts), "".join(html_parts)


def paragraph_content(paragraph):
    return xml_text_and_html(paragraph._p, paragraph.part)


def label_value(paragraphs, start, end, matcher):
    for index in range(start, end):
        label = compact(paragraphs[index].text)
        if matcher(label):
            for separator in ("：", ":"):
                if separator in label:
                    inline_value = compact(label.split(separator, 1)[1])
                    if inline_value:
                        return inline_value
            for next_index in range(index + 1, end):
                value = compact(paragraphs[next_index].text)
                if value:
                    return value
    return ""


def read_metadata(doc, marker_index):
    paragraphs = doc.paragraphs
    tdk_index = next(
        (i for i, p in enumerate(paragraphs[:marker_index]) if "TDK" in p.text.upper()), 0
    )
    image_start = next(
        (i for i, p in enumerate(paragraphs[tdk_index:marker_index], tdk_index)
         if re.search(r"图片\s*\d+", p.text)),
        marker_index,
    )
    title = label_value(
        paragraphs,
        tdk_index,
        image_start,
        lambda s: bool(re.match(r"^(?:seo\s*)?title\b|^title\s*[【:：]", s, re.I)),
    )
    description = label_value(
        paragraphs,
        tdk_index,
        image_start,
        lambda s: bool(re.match(r"^(?:meta\s*)?description\b", s, re.I)),
    )

    groups = []
    for index in range(image_start, marker_index):
        text = compact(paragraphs[index].text)
        if re.search(r"图片\s*\d+", text):
            groups.append({"label": text, "start": index, "end": marker_index})
    for group_index, group in enumerate(groups):
        if group_index + 1 < len(groups):
            group["end"] = groups[group_index + 1]["start"]
        start, end = group["start"], group["end"]
        group["location"] = label_value(
            paragraphs, start, end, lambda s: "建议位置" in s
        )
        group["subject"] = label_value(
            paragraphs, start, end, lambda s: "主题" in s
        )
        group["title"] = label_value(
            paragraphs, start, end, lambda s: "title" in s.lower() and "seo" not in s.lower()
        )
        group["alt"] = label_value(
            paragraphs, start, end, lambda s: "alt" in s.lower()
        )
        group["filename"] = next(
            (compact(paragraphs[i].text) for i in range(start, end)
             if compact(paragraphs[i].text).lower().endswith(".webp")),
            "",
        )
        if not group["filename"]:
            raise ValueError(f"Image filename missing in DOCX metadata: {group['label']}")
    if not title or not description:
        raise ValueError("TDK title or description is missing in DOCX metadata")
    return title, description, groups


def numbering_type(doc, paragraph):
    ppr = paragraph._p.pPr
    numpr = ppr.numPr if ppr is not None else None
    if numpr is None or numpr.numId is None:
        return None
    num_id = str(numpr.numId.val)
    level = int(numpr.ilvl.val) if numpr.ilvl is not None else 0
    numbering = doc.part.numbering_part.element
    abstract_id = None
    for num in numbering.findall(qn("w:num")):
        if num.get(qn("w:numId")) == num_id:
            abstract = num.find(qn("w:abstractNumId"))
            abstract_id = abstract.get(qn("w:val")) if abstract is not None else None
            break
    fmt = "bullet"
    for abstract in numbering.findall(qn("w:abstractNum")):
        if abstract.get(qn("w:abstractNumId")) != abstract_id:
            continue
        for item in abstract.findall(qn("w:lvl")):
            if item.get(qn("w:ilvl")) == str(level):
                numfmt = item.find(qn("w:numFmt"))
                if numfmt is not None:
                    fmt = numfmt.get(qn("w:val"), "bullet")
                break
    return ("ol" if fmt in {"decimal", "lowerLetter", "upperLetter", "lowerRoman", "upperRoman"} else "ul", num_id)


def table_html(table):
    rows = []
    for row_index, row in enumerate(table.rows):
        cells = []
        for cell in row.cells:
            value = "<br>".join(paragraph_content(p)[1] for p in cell.paragraphs if compact(paragraph_content(p)[0]))
            tag = "th scope=\"col\"" if row_index == 0 else "td"
            cells.append(f"<{tag}>{value}</{tag.split()[0]}>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    if not rows:
        return ""
    return '<div class="article-table-wrap"><table><thead>' + rows[0] + "</thead>" + (
        "<tbody>" + "".join(rows[1:]) + "</tbody>" if len(rows) > 1 else ""
    ) + "</table></div>"


def set_meta(html, selector, content):
    safe = escape(content, quote=True)
    pattern = rf'(<meta\s+{re.escape(selector)}\s+content=")[^"]*(")'
    html, count = re.subn(pattern, rf"\g<1>{safe}\2", html, count=1, flags=re.I)
    if count != 1:
        raise ValueError(f"Could not update metadata selector: {selector}")
    return html


def update_head(html, title, description):
    safe_title = escape(title)
    html, count = re.subn(r"<title>.*?</title>", f"<title>{safe_title}</title>", html, count=1, flags=re.S | re.I)
    if count != 1:
        raise ValueError("Page title element not found")
    html = set_meta(html, 'name="description"', description)
    html = set_meta(html, 'property="og:title"', title)
    html = set_meta(html, 'property="og:description"', description)
    pattern = r'(<script\s+type="application/ld\+json">)(.*?)(</script>)'
    match = re.search(pattern, html, flags=re.S | re.I)
    if match:
        data = json.loads(match.group(2))
        data["name"] = title
        data["description"] = description
        script = match.group(1) + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + match.group(3)
        html = html[:match.start()] + script + html[match.end():]
    return html


def image_html(group):
    filename = group["filename"]
    if not (BASE / "assets" / filename).is_file():
        raise FileNotFoundError(f"Image specified by DOCX is missing: assets/{filename}")
    alt = escape(group["alt"], quote=True)
    title = escape(group["title"], quote=True)
    subject = escape(group["subject"], quote=True)
    caption = escape(group["subject"])
    return (
        f'<figure><img src="assets/{escape(filename, quote=True)}" alt="{alt}" '
        f'title="{title}" data-subject="{subject}" loading="lazy" width="1200" height="650">'
        f"<figcaption>{caption}</figcaption></figure>"
    )


def target_heading(location):
    match = re.search(r"【([^】]+)】", location)
    return compact(match.group(1)) if match else ""


def article_units(doc, marker_index):
    units = []
    found_marker = False
    for item in doc.iter_inner_content():
        if not found_marker:
            if item.__class__.__name__ == "Paragraph" and item._p is doc.paragraphs[marker_index]._p:
                found_marker = True
            continue
        if item.__class__.__name__ == "Paragraph":
            text = compact(paragraph_content(item)[0])
            if not text:
                continue
            style = item.style.name
            list_info = numbering_type(doc, item)
            units.append({"kind": "paragraph", "text": text, "html": paragraph_content(item)[1], "style": style, "list": list_info})
        else:
            units.append({"kind": "table", "table": item})
    if not found_marker:
        raise ValueError("DOCX body marker was not found")
    return units


def figure_positions(units, groups):
    positions = {}
    for image_index, group in enumerate(groups):
        location = group["location"]
        if "引言段落下" in location or "intro" in location.lower():
            intro_index = next(
                (i for i, unit in enumerate(units) if unit["kind"] == "paragraph" and unit["style"].casefold() == "normal"),
                None,
            )
            if intro_index is None:
                raise ValueError("Cannot find introductory paragraph for an image")
            positions.setdefault(intro_index + 1, []).append(image_index)
            continue
        target = target_heading(location)
        target_norm = re.sub(r"\W+", "", target).casefold()
        heading_index = next(
            (i for i, unit in enumerate(units)
             if unit["kind"] == "paragraph" and unit["style"] == "Heading 2"
             and re.sub(r"\W+", "", unit["text"]).casefold() == target_norm),
            None,
        )
        if heading_index is None:
            raise ValueError(f"Image position heading not found in article body: {target}")
        insert_at = heading_index + 1
        while insert_at < len(units):
            unit = units[insert_at]
            if unit["kind"] == "paragraph" and unit["style"].startswith("Heading"):
                break
            if unit["kind"] in {"paragraph", "table"}:
                insert_at += 1
                break
            insert_at += 1
        positions.setdefault(insert_at, []).append(image_index)
    return positions


def render_article(units, groups):
    positions = figure_positions(units, groups)
    faq_start, faq_end, _ = faq_bounds(units)
    output = []
    active_list = None

    def close_list():
        nonlocal active_list
        if active_list:
            output.append(f"</{active_list[0]}>")
            active_list = None

    for index in range(len(units) + 1):
        if index == faq_end:
            close_list()
            output.append("</section>")
        if index == faq_start:
            close_list()
            output.append('<section class="faq-section" aria-labelledby="faq-heading">')
        for image_index in positions.get(index, []):
            close_list()
            output.append(image_html(groups[image_index]))
        if index == len(units):
            break
        unit = units[index]
        if unit["kind"] == "table":
            close_list()
            output.append(table_html(unit["table"]))
            continue
        text = unit["text"]
        style = unit["style"]
        list_info = unit["list"]
        in_faq = faq_start <= index < faq_end
        is_faq_heading = index == faq_start
        is_faq_question = in_faq and (
            bool(re.match(r"Heading [34]$", style))
            or (style.casefold() == "normal" and text.endswith(("?", "？")))
        )
        if list_info:
            tag, num_id = list_info
            if active_list != (tag, num_id):
                close_list()
                output.append(f"<{tag} class=\"article-list\">")
                active_list = (tag, num_id)
            output.append(f"<li>{escape(text)}</li>")
            continue
        close_list()
        safe = unit["html"]
        heading_match = re.match(r"Heading (\d+)", style)
        if is_faq_heading:
            output.append(f'<h2 id="faq-heading">{safe}</h2>')
        elif is_faq_question:
            output.append(f'<h3 class="faq-question">{safe}</h3>')
        elif heading_match:
            level = min(max(int(heading_match.group(1)), 1), 4)
            question_class = ' class="faq-question"' if in_faq and level in {3, 4} else ""
            output.append(f"<h{level}{question_class}>{safe}</h{level}>")
        elif style == "Title":
            output.append(f"<h1>{safe}</h1>")
        elif text.startswith("Lưu ý:") or text.startswith("Mẹo nhỏ:") or text.startswith("Mẹo xử lý lỗi:"):
            prefix, rest = text.split(":", 1)
            output.append(f'<div class="callout"><strong>{escape(prefix)}:</strong>{escape(rest)}</div>')
        elif not any(part.startswith('<p class="intro"') for part in output):
            output.append(f'<p class="intro">{safe}</p>')
        else:
            output.append(f"<p>{safe}</p>")
    close_list()
    rendered = '<article class="article">' + "".join(output) + "</article>"
    rendered = re.sub(
        r'<h3 class="faq-question">(.*?)</h3>\s*(<p>.*?</p>)',
        r'<details class="faq-item"><summary class="faq-question">\1</summary><div class="faq-answer">\2</div></details>',
        rendered,
        flags=re.S,
    )
    return rendered


def faq_bounds(units):
    faq_start = next(
        (i for i, unit in enumerate(units)
         if unit["kind"] == "paragraph"
         and unit["style"].startswith("Heading")
         and re.search(r"câu hỏi thường gặp|giải đáp thắc mắc|\bfaq\b", unit["text"], re.I)),
        None,
    )
    if faq_start is None:
        raise ValueError("FAQ heading was not found in DOCX article body")

    faq_level_match = re.match(r"Heading (\d+)", units[faq_start]["style"])
    faq_level = int(faq_level_match.group(1)) if faq_level_match else 2
    faq_end = len(units)
    for index, unit in enumerate(units[faq_start + 1:], faq_start + 1):
        if unit["kind"] == "paragraph":
            heading_match = re.match(r"Heading (\d+)", unit["style"])
            if heading_match and int(heading_match.group(1)) <= faq_level:
                faq_end = index
                break
    return faq_start, faq_end, faq_level


def faq_entities(units):
    faq_start, faq_end, _ = faq_bounds(units)
    section = units[faq_start + 1:faq_end]

    entities = []
    question = None
    answers = []

    def save_pair():
        answer = compact(" ".join(answers))
        if question and answer:
            entities.append({
                "@type": "Question",
                "name": question,
                "acceptedAnswer": {"@type": "Answer", "text": answer},
            })

    for unit in section:
        if unit["kind"] != "paragraph":
            continue
        text = unit["text"]
        style = unit["style"]
        is_question_heading = bool(re.match(r"Heading [34]$", style))
        is_plain_question = style.casefold() == "normal" and text.endswith(("?", "？"))
        if is_question_heading or is_plain_question:
            save_pair()
            question, answers = text, []
        elif question and not style.startswith("Heading"):
            answers.append(text)
    save_pair()
    if not entities:
        raise ValueError("FAQ section has no complete question and answer pairs")
    return entities


def update_faq_schema(html, entities):
    pattern = r'<script\s+type="application/ld\+json"\s+data-faq-schema>.*?</script>'
    schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": entities,
    }
    element = (
        '<script type="application/ld+json" data-faq-schema>'
        + json.dumps(schema, ensure_ascii=False, separators=(",", ":"))
        + "</script>"
    )
    if re.search(pattern, html, flags=re.S | re.I):
        return re.sub(pattern, lambda _: element, html, count=1, flags=re.S | re.I)
    return html.replace("</head>", element + "</head>", 1)


def rebuild(page, docname):
    html_path = BASE / page
    html = html_path.read_text(encoding="utf-8")
    doc = Document(BASE / "articles" / docname)
    marker_index = next(
        (i for i, p in enumerate(doc.paragraphs)
         if "正文" in p.text and re.search(r"第\s*\d+\s*篇", p.text)),
        None,
    )
    if marker_index is None:
        raise ValueError(f"Article body marker not found: {docname}")
    title, description, groups = read_metadata(doc, marker_index)
    units = article_units(doc, marker_index)
    article = render_article(units, groups)
    entities = faq_entities(units)
    html = update_head(html, title, description)
    html = update_faq_schema(html, entities)
    html, count = re.subn(r'<article class="article">.*?</article>', article, html, count=1, flags=re.S)
    if count != 1:
        raise ValueError(f"Article element not found in {page}")
    html_path.write_text(html, encoding="utf-8")


for page, docname in PAIRS:
    rebuild(page, docname)
    print(f"Generated {page} from the body and metadata in articles/{docname}")

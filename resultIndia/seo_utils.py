"""Server-side HTML sanitization, semantic parsing, and SEO metadata helpers.

Keeps all critical job, admission, syllabus, and listing content rendered in the
initial HTML response so search engines and non-JavaScript AI crawlers receive
complete, structured information without client-side rendering.
"""
from dataclasses import dataclass, field
from datetime import datetime
import html as html_lib
from html.parser import HTMLParser
import re
from urllib.parse import urlparse


BLOCKED_TAGS = frozenset({
    'script', 'style', 'iframe', 'object', 'embed', 'form',
    'input', 'button', 'textarea', 'select', 'link', 'meta',
})
VOID_TAGS = frozenset({'br', 'hr', 'img', 'wbr'})
ALLOWED_RICH_TAGS = frozenset({
    'p', 'br', 'hr', 'ul', 'ol', 'li', 'strong', 'b', 'em', 'i', 'u',
    'span', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'a', 'table',
    'thead', 'tbody', 'tfoot', 'tr', 'th', 'td', 'caption', 'sup', 'sub',
})

DATE_FORMATS = (
    '%B %d, %Y',
    '%b %d, %Y',
    '%d %B %Y',
    '%d %b %Y',
    '%d/%m/%Y',
    '%d-%m-%Y',
    '%d.%m.%Y',
    '%Y-%m-%d',
    '%B %Y',
    '%b %Y',
)

_DATE_REGEX = re.compile(
    r'\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}'
)
_EXAM_DATE_REGEX = re.compile(
    r'(?:\b\d{4}[-/.]\d{1,2}[-/.]\d{1,2}\b'
    r'|\d{1,2}\s*(?:[-–]|to)\s*\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}'
    r'|\d{1,2}\s*[-\s]\s*[A-Za-z]{3,9}\s*[-\s]\s*\d{4}'
    r'|(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}'
    r'|\b\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}\b'
    r'|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s*[/–-]\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}'
    r'|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})',
    re.IGNORECASE,
)


@dataclass
class _Node:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)
    text: str = ''

    def iter_descendants(self):
        for child in self.children:
            yield child
            yield from child.iter_descendants()

    def find_all(self, *tags):
        tag_set = set(tags)
        return [n for n in self.iter_descendants() if n.tag in tag_set]

    def text_content(self):
        if self.tag == '#text':
            return self.text
        if self.tag == 'br':
            return '\n'
        return ''.join(child.text_content() for child in self.children)

    def inner_html(self):
        parts = []
        for child in self.children:
            parts.append(child.outer_html())
        return ''.join(parts)

    def outer_html(self):
        if self.tag == '#text':
            return html_lib.escape(self.text, quote=False)
        if self.tag == '#root':
            return self.inner_html()
        attr_str = _serialize_attrs(self.attrs)
        if self.tag in VOID_TAGS:
            return f'<{self.tag}{attr_str}>'
        return f'<{self.tag}{attr_str}>{self.inner_html()}</{self.tag}>'


def _is_safe_url(url, allow_http=True):
    parsed = urlparse(url.strip())
    if not parsed.scheme:
        return url.strip().startswith(('/', '#', './', '../'))
    scheme = parsed.scheme.lower()
    if scheme == 'https':
        return True
    if scheme == 'http':
        return allow_http
    return False


def _serialize_attrs(attrs):
    if not attrs:
        return ''
    parts = []
    for key, val in attrs.items():
        if val is None:
            parts.append(f' {key}')
        else:
            parts.append(f' {key}="{html_lib.escape(str(val), quote=True)}"')
    return ''.join(parts)


class _SafeTreeBuilder(HTMLParser):
    """Build a sanitized lightweight DOM tree from untrusted HTML fragments."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _Node('#root')
        self.stack = [self.root]
        self.blocked_depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in BLOCKED_TAGS:
            if tag not in VOID_TAGS:
                self.blocked_depth += 1
            return
        if self.blocked_depth > 0:
            return
        if tag not in ALLOWED_RICH_TAGS:
            # Unwrap unknown tags while keeping their inner text/elements.
            return

        clean_attrs = {}
        for k, v in attrs:
            if not k:
                continue
            k_lower = k.lower()
            if k_lower.startswith('on') or k_lower == 'style':
                continue
            val = (v or '').strip()
            if k_lower in ('href', 'src', 'xlink:href'):
                if not _is_safe_url(val, allow_http=(k_lower == 'href')):
                    continue
                if k_lower == 'href' and val.startswith(('http://', 'https://')):
                    clean_attrs['rel'] = 'noopener noreferrer'
                    clean_attrs['target'] = '_blank'
                clean_attrs[k_lower] = val
            elif k_lower in ('colspan', 'rowspan') and val.isdigit():
                clean_attrs[k_lower] = val
            elif k_lower in ('scope', 'alt', 'title', 'aria-label'):
                clean_attrs[k_lower] = val

        node = _Node(tag=tag, attrs=clean_attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        tag = tag.lower()
        if tag in ALLOWED_RICH_TAGS and tag not in VOID_TAGS and self.stack[-1].tag == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in BLOCKED_TAGS:
            if tag not in VOID_TAGS and self.blocked_depth > 0:
                self.blocked_depth -= 1
            return
        if self.blocked_depth > 0 or tag not in ALLOWED_RICH_TAGS or tag in VOID_TAGS:
            return
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag == tag:
                del self.stack[idx:]
                break

    def handle_data(self, data):
        if self.blocked_depth > 0 or not data:
            return
        self.stack[-1].children.append(_Node(tag='#text', text=data))


def _parse_html(raw_html):
    if not raw_html:
        return _Node('#root')
    # Unescape once if double-encoded or normalize nbsp only during text extraction.
    builder = _SafeTreeBuilder()
    builder.feed(str(raw_html))
    builder.close()
    return builder.root


def _clean_whitespace(text):
    return re.sub(r'\s+', ' ', (text or '').replace('\u00a0', ' ')).strip()


def _get_text_items(root, selectors=('li', 'p')):
    nodes = root.find_all(*selectors)
    items = [_clean_whitespace(n.text_content()) for n in nodes]
    items = [item for item in items if item]
    if items:
        return items

    lines = [_clean_whitespace(line) for line in root.text_content().splitlines()]
    lines = [line for line in lines if line]
    if lines:
        return lines

    full = _clean_whitespace(root.text_content())
    return [full] if full else []


def _split_label_value(text):
    if ':' not in text:
        return text.strip(), ''
    label, value = text.split(':', 1)
    return label.strip(), value.strip()


def _parse_date_fee_items(raw_html, is_fee=False):
    root = _parse_html(raw_html)
    items = []
    for text in _get_text_items(root):
        label, value = _split_label_value(text)
        if is_fee and label.lower().startswith('for '):
            label = label[4:].strip()
        color_class = 'text-black'
        if is_fee:
            v_lower = value.lower()
            if '0/-' in value or value == '0' or 'nil' in v_lower or 'exempted' in v_lower:
                color_class = 'text-green-700'
        else:
            l_lower = label.lower()
            if 'last date' in l_lower:
                color_class = 'text-red-700'
            elif 'exam date' in l_lower:
                color_class = 'text-indigo-700'
        items.append({
            'label': label,
            'value': value,
            'color_class': color_class,
        })
    return items


def _parse_age_data(raw_html):
    root = _parse_html(raw_html)
    cards = []
    notes = []
    for text in _get_text_items(root):
        if ':' in text:
            label, value = _split_label_value(text)
            if '(' in value:
                idx = value.index('(')
                main_val = value[:idx].strip()
                bracket_val = value[idx:].strip()
            else:
                main_val = value
                bracket_val = ''
            cards.append({
                'label': label,
                'main_value': main_val,
                'bracket_value': bracket_val,
            })
        else:
            notes.append(text)
    return {'cards': cards, 'notes': notes}


def _style_table_cell_lists(cell_node):
    for ul in cell_node.find_all('ul'):
        ul.attrs['class'] = 'list-disc pl-5 space-y-2 mt-2 mb-2 text-black'
    for ol in cell_node.find_all('ol'):
        ol.attrs['class'] = 'list-decimal pl-5 space-y-2 mt-2 mb-2 text-black'


def _parse_tables_section(raw_html, section_index):
    if not raw_html or not str(raw_html).strip():
        return []
    root = _parse_html(raw_html)
    tables = root.find_all('table')
    rendered = []

    if section_index == 0:
        theme = {
            'heading_band': 'heading-band heading-band--blue font-display font-extrabold text-xl mb-6',
            'icon': 'p-2.5 rounded-xl bg-gradient-to-br from-blue-500 to-blue-700 text-white shadow-md material-symbols-outlined text-xl',
            'header_bar': 'px-6 py-5 border-b border-amber-300 bg-rose-800',
            'header_text': 'font-display font-extrabold text-lg text-white flex items-center gap-2',
            'dot': 'w-2 h-2 rounded-full bg-green-400',
        }
    else:
        theme = {
            'heading_band': 'heading-band heading-band--pink font-display font-extrabold text-xl mb-6',
            'icon': 'p-2.5 rounded-xl bg-gradient-to-br from-rose-500 to-pink-700 text-white shadow-md material-symbols-outlined text-xl',
            'header_bar': 'px-6 py-5 border-b border-pink-200/50 bg-gradient-to-r from-pink-900 via-fuchsia-900 to-pink-800',
            'header_text': 'font-display font-extrabold text-lg text-slate-50 flex items-center gap-2',
            'dot': 'w-2 h-2 rounded-full bg-pink-300',
        }

    if not tables:
        inner = root.inner_html().strip()
        if inner:
            rendered.append({
                'kind': 'rich',
                'title': 'Eligibility & Details' if section_index == 0 else 'Vacancy Details',
                'html': inner,
                'theme': theme,
            })
        return rendered

    for table in tables:
        rows = table.find_all('tr')
        if not rows:
            continue

        title_text = 'Important Details'
        start_index = 0
        first_cells = rows[0].find_all('td', 'th')
        if len(first_cells) == 1:
            candidate = _clean_whitespace(first_cells[0].text_content())
            if candidate:
                title_text = candidate
            start_index = 1

        headers = []
        if start_index < len(rows):
            potential_headers = rows[start_index].find_all('td', 'th')
            if len(potential_headers) > 1:
                for cell in potential_headers:
                    _style_table_cell_lists(cell)
                    headers.append(cell.inner_html())
                start_index += 1

        body_rows = []
        for idx in range(start_index, len(rows)):
            cells = rows[idx].find_all('td', 'th')
            if not cells:
                continue
            row_cells = []
            for c_idx, cell in enumerate(cells):
                _style_table_cell_lists(cell)
                is_first_col = c_idx == 0 and len(cells) > 1 and 'colspan' not in cell.attrs
                row_cells.append({
                    'html': cell.inner_html(),
                    'colspan': cell.attrs.get('colspan', ''),
                    'rowspan': cell.attrs.get('rowspan', ''),
                    'is_first_col': is_first_col,
                })
            body_rows.append({'cells': row_cells, 'alt': idx % 2 != 0})

        rendered.append({
            'kind': 'table',
            'title': title_text,
            'headers': headers,
            'rows': body_rows,
            'theme': theme,
        })

    return rendered


def _resolve_link_theme(label):
    lower = label.lower()
    if any(k in lower for k in ('apply', 'login', 'registration')):
        return {
            'border': 'border-l-4 border-l-indigo-500',
            'card_bg': 'bg-indigo-100 border-indigo-300 ring-1 ring-indigo-200',
            'text_class': 'text-indigo-700',
            'icon': 'touch_app',
            'subtext': 'Application',
        }
    if any(k in lower for k in ('notice', 'notification', 'corrigendum')):
        return {
            'border': 'border-l-4 border-l-sky-500',
            'card_bg': 'bg-white',
            'text_class': 'text-sky-700',
            'icon': 'download',
            'subtext': 'Notification',
        }
    if any(k in lower for k in ('result', 'score', 'answer key')):
        return {
            'border': 'border-l-4 border-l-amber-500',
            'card_bg': 'bg-white',
            'text_class': 'text-amber-700',
            'icon': 'military_tech',
            'subtext': 'Result',
        }
    if any(k in lower for k in ('admit', 'exam city', 'interview letter')):
        return {
            'border': 'border-l-4 border-l-pink-500',
            'card_bg': 'bg-white',
            'text_class': 'text-pink-700',
            'icon': 'badge',
            'subtext': 'Admit Card',
        }
    if any(k in lower for k in ('website', 'official')):
        return {
            'border': 'border-l-4 border-l-emerald-500',
            'card_bg': 'bg-emerald-100 border-emerald-300 ring-1 ring-emerald-200',
            'text_class': 'text-emerald-700',
            'icon': 'public',
            'subtext': 'Website',
        }
    return {
        'border': 'border-l-4 border-l-slate-400',
        'card_bg': 'bg-white',
        'text_class': 'text-slate-700',
        'icon': 'link',
        'subtext': 'Link',
    }


def _parse_quick_links(raw_html):
    if not raw_html:
        return []
    text_val = str(raw_html).strip()
    if text_val.startswith(('http://', 'https://')) and '<' not in text_val:
        if _is_safe_url(text_val, allow_http=True):
            return [{
                'label': 'Official Notification / Apply Link',
                'url': text_val,
                'theme': _resolve_link_theme('Official Notification'),
            }]
        return []

    root = _parse_html(raw_html)
    links = []
    for row in root.find_all('tr'):
        cells = row.find_all('td', 'th')
        if len(cells) < 2:
            continue
        label = _clean_whitespace(cells[0].text_content())
        anchors = cells[1].find_all('a')
        if not label or not anchors:
            continue
        url = (anchors[0].attrs.get('href') or '').strip()
        if not url or not _is_safe_url(url, allow_http=True):
            continue
        links.append({
            'label': label,
            'url': url,
            'theme': _resolve_link_theme(label),
        })

    if not links:
        for anchor in root.find_all('a'):
            url = (anchor.attrs.get('href') or '').strip()
            label = _clean_whitespace(anchor.text_content()) or 'Official Link'
            if url and _is_safe_url(url, allow_http=True):
                links.append({
                    'label': label,
                    'url': url,
                    'theme': _resolve_link_theme(label),
                })

    return links


def build_job_detail_context(job):
    """Parse all stored HTML fields for a Job/Admission/SyllabusCertificate on the server."""
    short_info_text = _clean_whitespace(_parse_html(job.short_information).text_content())
    important_dates = _parse_date_fee_items(job.important_dates, is_fee=False)
    application_fees = _parse_date_fee_items(job.application_fee, is_fee=True)
    age_data = _parse_age_data(job.age_limit)

    tables = []
    if getattr(job, 'eligibility', None):
        tables.extend(_parse_tables_section(job.eligibility, 0))
    if getattr(job, 'vacancy_details', None):
        tables.extend(_parse_tables_section(job.vacancy_details, 1))

    mode_points = []
    if getattr(job, 'mode_of_selection', None):
        mode_root = _parse_html(job.mode_of_selection)
        mode_points = _get_text_items(mode_root, ('li',))

    quick_links = _parse_quick_links(job.apply_link)
    post_date_iso = parse_post_date_iso(getattr(job, 'post_date', ''))

    # Build grounded FAQs from the actual record rather than hardcoded age ranges.
    age_summary = ', '.join(
        f"{c['label']}: {c['main_value']}" for c in age_data['cards'] if c['main_value']
    )
    if not age_summary and age_data['notes']:
        age_summary = age_data['notes'][0]
    if not age_summary:
        age_summary = 'Check the official notification in the Important Links section for post-wise age limits and relaxation rules.'

    last_date_text = extract_last_date(job.important_dates)
    apply_answer = (
        'Open the Apply / Official Link from Quick Actions above, complete registration, '
        'fill out the application form carefully, and submit before the closing date.'
    )
    if last_date_text:
        apply_answer = f'{apply_answer} ({last_date_text}).'

    faqs = [
        {
            'question': f'How to apply or check {job.name_of_post}?',
            'answer': apply_answer,
        },
        {
            'question': f'What is the age limit for {job.name_of_post}?',
            'answer': age_summary,
        },
    ]

    return {
        'short_info_text': short_info_text,
        'important_dates': important_dates,
        'application_fees': application_fees,
        'age_cards': age_data['cards'],
        'age_notes': age_data['notes'],
        'rendered_tables': tables,
        'mode_points': mode_points,
        'quick_links': quick_links,
        'post_date_iso': post_date_iso,
        'faqs': faqs,
    }


def _candidate_lines(raw_html):
    if not raw_html:
        return [], ''
    root = _parse_html(raw_html)
    lines = []
    for node in root.find_all('tr', 'li', 'p', 'div'):
        cells = node.find_all('td', 'th')
        if len(cells) >= 2:
            left = _clean_whitespace(cells[0].text_content())
            right = _clean_whitespace(cells[1].text_content())
            if left or right:
                lines.append(f'{left} : {right}')
        else:
            txt = _clean_whitespace(node.text_content())
            if txt:
                lines.append(txt)
    if not lines:
        lines = [
            _clean_whitespace(line)
            for line in root.text_content().splitlines()
            if _clean_whitespace(line)
        ]
    return lines, _clean_whitespace(root.text_content())


def extract_last_date(raw_html):
    """Extract 'Last Date: ...' badge text server-side for Latest Jobs."""
    if not raw_html:
        return ''
    lines, full_text = _candidate_lines(raw_html)
    for line in lines:
        lower = line.lower()
        if 'last date' in lower or 'closing date' in lower:
            if ':' in line:
                val = line.split(':', 1)[1].strip().splitlines()[0].strip()
                m = _DATE_REGEX.search(val)
                if m:
                    return f'Last Date: {m.group(0)}'
                if val and len(val) <= 30:
                    return f'Last Date: {val}'
            else:
                m = _DATE_REGEX.search(line)
                if m:
                    return f'Last Date: {m.group(0)}'

    fallback = re.search(
        r'last\s*date[^\d]*(\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})',
        full_text,
        re.IGNORECASE,
    )
    if fallback:
        return f'Last Date: {fallback.group(1)}'
    return ''


def extract_exam_date(raw_html):
    """Extract 'Exam Date: ...' badge text server-side for Admit Cards."""
    if not raw_html:
        return 'Exam Date: As per Schedule'
    lines, full_text = _candidate_lines(raw_html)
    exam_keywords = (
        'exam date', 'examination date', 'cbt date', 'cbt exam',
        'exam start', 'tier i exam', 'tier-1 exam', 'tier 1 exam',
        'tier ii exam', 'tier-2 exam', 'tier 2 exam', 'paper 1 exam',
        'paper i exam', 'written exam', 'pet/pst', 'pet / pst',
        'skill test', 'interview date', 'date of exam', 'exam schedule',
        'exam city',
    )
    for line in lines:
        lower = line.lower()
        if any(kw in lower for kw in exam_keywords):
            content = line.split(':', 1)[1].strip() if ':' in line else line
            m = _EXAM_DATE_REGEX.search(content)
            if m:
                return f'Exam Date: {m.group(0)}'
            cleaned = _clean_whitespace(content)
            if cleaned and len(cleaned) <= 25 and 'click here' not in cleaned.lower():
                return f'Exam Date: {cleaned}'

    for line in lines:
        lower = line.lower()
        if 'admit card' in lower or 'hall ticket' in lower:
            content = line.split(':', 1)[1].strip() if ':' in line else line
            m = _EXAM_DATE_REGEX.search(content)
            if m:
                return f'Exam Date: {m.group(0)}'

    fallback = re.search(
        r'(?:exam\s*date|examination\s*date|cbt\s*date)[^\d]{0,25}'
        r'(\d{1,2}\s*(?:[-–]|to)\s*\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}'
        r'|\d{1,2}\s*[-\s]\s*[A-Za-z]{3,9}\s*[-\s]\s*\d{4}'
        r'|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}'
        r'|[A-Za-z]{3,9}\s+\d{4})',
        full_text,
        re.IGNORECASE,
    )
    if fallback:
        return f'Exam Date: {fallback.group(1)}'
    return 'Exam Date: As per Schedule'


def extract_result_date(raw_html, raw_post_date=''):
    """Extract 'Declared: ...' badge text server-side for Results."""
    if raw_html:
        lines, full_text = _candidate_lines(raw_html)
        result_keywords = (
            'result declared', 'result declaration', 'result available',
            'result date', 'final result', 'tier i result', 'tier 1 result',
            'tier ii result', 'tier 2 result', 'pre result', 'mains result',
            'score card', 'marks available', 'merit list', 'result out',
        )
        for line in lines:
            lower = line.lower()
            if any(kw in lower for kw in result_keywords):
                content = line.split(':', 1)[1].strip() if ':' in line else line
                m = _EXAM_DATE_REGEX.search(content)
                if m:
                    return f'Declared: {m.group(0)}'
                cleaned = _clean_whitespace(content)
                if cleaned and len(cleaned) <= 25 and 'click here' not in cleaned.lower():
                    return f'Declared: {cleaned}'

        fallback = re.search(
            r'(?:result\s*declared|result\s*available|result\s*date|final\s*result)[^\d]{0,25}'
            r'(\d{1,2}\s*(?:[-–]|to)\s*\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}'
            r'|\d{1,2}\s*[-\s]\s*[A-Za-z]{3,9}\s*[-\s]\s*\d{4}'
            r'|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}'
            r'|[A-Za-z]{3,9}\s+\d{4})',
            full_text,
            re.IGNORECASE,
        )
        if fallback:
            return f'Declared: {fallback.group(1)}'

    if raw_post_date:
        m = _EXAM_DATE_REGEX.search(raw_post_date)
        if m:
            return f'Declared: {m.group(0)}'

    return 'Declared: Available'


def parse_post_date_iso(raw_date):
    """Parse common Indian exam portal date strings to ISO YYYY-MM-DD for sitemaps and JSON-LD."""
    if not raw_date:
        return ''
    cleaned = _clean_whitespace(str(raw_date))
    iso_prefix = re.match(r'^(\d{4}-\d{2}-\d{2})\b', cleaned)
    if iso_prefix:
        try:
            datetime.strptime(iso_prefix.group(1), '%Y-%m-%d')
            return iso_prefix.group(1)
        except ValueError:
            pass
    # Strip trailing time or ordinal suffixes like '1st', '2nd', '3rd', '4th'
    cleaned = re.sub(r'(\d{1,2})(?:st|nd|rd|th)\b', r'\1', cleaned, flags=re.IGNORECASE)
    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            continue
    return ''

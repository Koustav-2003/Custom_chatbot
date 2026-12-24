import re
from datetime import datetime

HEADER = re.compile(r'^\s*\[?(?P<date>\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4})\s*,?\s+(?P<time>\d{1,2}:\d{2}(?::\d{2})?\s*(?:[AaPp]\.?\s*[Mm]\.?)?)\]?\s*(?:[-–—]\s*)?(?P<rest>.*)$')
MEDIA = re.compile(r'^\s*(?:<Media omitted>|image omitted|video omitted|audio omitted|sticker omitted|GIF omitted|document omitted|\u200e?<attached:.*?>)\s*$', re.I)
SYSTEM = re.compile(r'^\s*(?:Messages and calls are end-to-end encrypted|You deleted this message|This message was deleted|Waiting for this message|Missed (?:voice|video) call|Voice call|Video call)\.?\s*$', re.I)
MARKERS = '\u200e\u200f\u202a\u202b\u202c\u202d\u202e\ufeff'

class ParseError(ValueError):
    pass


def timestamp(day, clock, date_order):
    pieces = re.split(r'[/.\-]', day)
    left, right, year = map(int, pieces)
    if year < 100:
        year += 2000 if year < 70 else 1900
    month, date = (left, right) if date_order == 'MDY' else (right, left)
    normal = re.sub(r'[.\s]', '', clock).upper()
    parsed = None
    for fmt in ('%I:%M:%S%p', '%I:%M%p', '%H:%M:%S', '%H:%M'):
        try:
            parsed = datetime.strptime(normal, fmt).time()
            break
        except ValueError:
            continue
    if parsed is None:
        raise ValueError('Unrecognized time')
    return datetime(year, month, date, parsed.hour, parsed.minute, parsed.second)


def parse_export(raw, date_order='DMY'):
    if date_order not in {'DMY', 'MDY'}:
        raise ParseError('Choose DMY or MDY date order.')
    try:
        content = raw.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise ParseError('The export must be a UTF-8 WhatsApp .txt file.') from exc
    content = content.replace('\r\n', '\n').replace('\r', '\n')
    messages, current = [], None
    recognized = invalid = system_count = 0
    def finish():
        nonlocal current, system_count
        if current is None:
            return
        text = '\n'.join(current.pop('lines')).strip('\n')
        if MEDIA.fullmatch(text) or SYSTEM.fullmatch(text) or not text.strip():
            system_count += 1
        else:
            current['text'] = text
            messages.append(current)
        current = None
    for raw_line in content.split('\n'):
        line = raw_line.lstrip(MARKERS)
        match = HEADER.match(line)
        if not match:
            if current is not None:
                current['lines'].append(raw_line)
            continue
        finish()
        recognized += 1
        try:
            at = timestamp(match.group('date'), match.group('time'), date_order)
        except ValueError:
            invalid += 1
            continue
        rest = match.group('rest').lstrip(MARKERS)
        if ': ' not in rest:
            system_count += 1
            continue
        sender, text = rest.split(': ', 1)
        sender = sender.strip(MARKERS + ' \t')
        if not sender or len(sender) > 120:
            system_count += 1
            continue
        current = {'timestamp': at.isoformat(timespec='seconds'), 'sender': sender, 'lines': [text]}
    finish()
    if invalid:
        raise ParseError(f'{invalid} message date(s) could not be parsed. Try the other date order.')
    if not recognized or not messages:
        raise ParseError('No supported WhatsApp messages found. Export a plain-text chat without media; choose the correct date order.')
    messages.sort(key=lambda item: item['timestamp'])
    senders = sorted({m['sender'] for m in messages})
    return messages, {'senders': senders, 'messages': len(messages), 'excluded': system_count}


def build_examples(messages, me, her, gap_hours=6, burst_minutes=10):
    if me == her:
        raise ValueError('Select two different senders.')
    selected = [m for m in messages if m['sender'] in {me, her}]
    if len({m['sender'] for m in selected}) < 2:
        raise ValueError('Both selected senders must have messages.')
    groups = []
    session_id = 0
    for m in selected:
        at = datetime.fromisoformat(m['timestamp'])
        if groups:
            last_at = datetime.fromisoformat(groups[-1]['last_at'])
            minutes = (at-last_at).total_seconds() / 60
        else:
            minutes = float('inf')
        if groups and minutes > gap_hours * 60:
            session_id += 1
        if groups and groups[-1]['sender'] == m['sender'] and 0 <= minutes <= burst_minutes:
            groups[-1]['parts'].append(m['text'])
            groups[-1]['last_at'] = m['timestamp']
        else:
            groups.append({'sender': m['sender'], 'parts': [m['text']], 'start_at': m['timestamp'], 'last_at': m['timestamp'], 'session_id': session_id})
    examples = []
    for index, item in enumerate(groups):
        if item['sender'] != her or index == 0:
            continue
        before = groups[index - 1]
        distance = (datetime.fromisoformat(item['start_at']) - datetime.fromisoformat(before['last_at'])).total_seconds()
        if before['sender'] != me or distance < 0 or distance > gap_hours * 3600:
            continue
        context = []
        for earlier in groups[max(0, index - 4):index - 1]:
            age = (datetime.fromisoformat(before['start_at']) - datetime.fromisoformat(earlier['last_at'])).total_seconds()
            if 0 <= age <= gap_hours * 3600:
                context.append({'speaker': 'me' if earlier['sender'] == me else 'her', 'messages': earlier['parts']})
        examples.append({'timestamp': item['start_at'], 'session_id': item['session_id'], 'context': context, 'prompt_parts': before['parts'], 'reply_parts': item['parts']})
    if len(examples) < 5:
        raise ValueError('At least five paired exchanges are needed after filtering and grouping.')
    return examples

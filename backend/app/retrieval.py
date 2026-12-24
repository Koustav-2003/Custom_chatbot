import math
import re
from collections import Counter

TOKEN = re.compile(r'[^\W_]+', re.UNICODE)


def normalize(text):
    return ' '.join(TOKEN.findall(text.casefold()))


def chars(text):
    text = ' ' + normalize(text) + ' '
    return Counter(text[i:i+3] for i in range(max(0, len(text)-2)))


def similarity(a, b):
    if not a or not b:
        return 0.0
    overlap = sum(min(v, b.get(k, 0)) for k, v in a.items())
    return 2 * overlap / (sum(a.values()) + sum(b.values()))


def retrieve(examples, query, limit=10):
    query_chars = chars(query[:2000])
    scored = []
    for index, item in enumerate(examples):
        c = chars(' '.join(item['prompt_parts'])[:2000])
        score = similarity(query_chars, c)
        scored.append((score, index, item))
    scored.sort(key=lambda row: (-row[0], -row[1]))
    selected, seen = [], set()
    for score, _, item in scored:
        signature = (tuple(item['prompt_parts']), tuple(item['reply_parts']))
        if signature in seen:
            continue
        seen.add(signature)
        selected.append(item)
        if len(selected) >= limit:
            break
    return selected

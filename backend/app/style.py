import re
from collections import Counter

WORDS = re.compile(r"[^\W_]+(?:['’-][^\W_]+)?", re.UNICODE)
EMOJI = re.compile(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]')


def summarize(examples):
    messages = [p for e in examples for p in e['reply_parts']]
    counter, phrases, emoji = Counter(), Counter(), Counter()
    for message in messages:
        words = [w.casefold() for w in WORDS.findall(message)]
        counter.update(w for w in words if 2 <= len(w) <= 40)
        phrases.update(' '.join(pair) for pair in zip(words,words[1:]) if all(2 <= len(w) <= 40 for w in pair))
        emoji.update(EMOJI.findall(message))
    char_lengths = sorted(len(m) for m in messages)
    bursts = [len(e['reply_parts']) for e in examples]
    return {'examples': len(examples), 'messages': len(messages), 'median_characters': char_lengths[len(char_lengths)//2] if char_lengths else 0,
            'emoji_messages': sum(bool(EMOJI.search(m)) for m in messages), 'top_emojis': emoji.most_common(8),
            'common_words': counter.most_common(20), 'common_phrases': [(p,n) for p,n in phrases.most_common(15) if n >= 2],
            'punctuation_messages': {'question':sum('?' in m for m in messages), 'exclamation':sum('!' in m for m in messages), 'ellipsis':sum('...' in m or '…' in m for m in messages)},
            'bengali_script_messages':sum(bool(re.search(r'[\u0980-\u09ff]',m)) for m in messages),
            'latin_script_messages':sum(bool(re.search(r'[A-Za-z]',m)) for m in messages),
            'multi_message_replies': sum(n > 1 for n in bursts),
            'note': 'Latin-script counts combine Banglish, Hinglish and English; script alone cannot identify these languages. Humour, language switching and emotional tone are inferred from context, not reliably measured by counts.'}

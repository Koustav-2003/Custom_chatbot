import argparse
import json
import os
from collections import Counter
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from backend.app import database, parser, style

def main():
    arg = argparse.ArgumentParser(description="Import a WhatsApp text export locally")
    arg.add_argument("file", type=Path)
    arg.add_argument("--date-order", choices=["DMY", "MDY"], default="DMY")
    args = arg.parse_args()
    messages, metadata = parser.parse_export(args.file.read_bytes(), args.date_order)
    counts = Counter(m["sender"] for m in messages)
    names = sorted(counts, key=counts.get, reverse=True)
    print("Senders:")
    for index, name in enumerate(names, 1):
        print(f"{index}. {name} ({counts[name]} messages)")
    def choose(label):
        value = int(input(label))
        if value < 1 or value > len(names):
            raise ValueError("Invalid sender number.")
        return names[value-1]
    me = choose("Your number: ")
    her = choose("Anushka's number: ")
    examples = parser.build_examples(messages, me, her)
    sessions = list(dict.fromkeys(e["session_id"] for e in examples))
    if len(sessions) < 2:
        raise ValueError("At least two separate chat sessions are needed for a held-out test set.")
    cut = max(1, min(len(sessions)-1, int(len(sessions)*0.8)))
    test_sessions = set(sessions[cut:])
    train = [e for e in examples if e["session_id"] not in test_sessions]
    test = [e for e in examples if e["session_id"] in test_sessions]
    profile = style.summarize(train)
    with database.connect() as db:
        values = (json.dumps(train, ensure_ascii=False), json.dumps(test, ensure_ascii=False), json.dumps(profile, ensure_ascii=False))
        if os.getenv("DATABASE_URL", "").strip():
            db.execute("INSERT INTO dataset (id,training,heldout,profile) VALUES (1,%s,%s,%s) ON CONFLICT (id) DO UPDATE SET training=EXCLUDED.training, heldout=EXCLUDED.heldout, profile=EXCLUDED.profile", values)
        else:
            db.execute("INSERT OR REPLACE INTO dataset (id,training,heldout,profile) VALUES (1,?,?,?)", values)
    print(f"Imported {len(train)} retrieval examples and {len(test)} held-out examples. Existing chatbot history was kept.")
    print("The original export is not copied. The database contains sensitive conversation excerpts.")

if __name__ == "__main__":
    main()


import sys

import tiktoken

sys.stdout.reconfigure(encoding="utf-8")

TEXTS = {
    "English": "I love eating pizza with my friends on Sunday.",
    "Hindi": "मुझे रविवार को अपने दोस्तों के साथ पिज़्ज़ा खाना पसंद है।",
    "Python": 'if day == "Sunday": love(eat("pizza", with_=my_friends))',
    "Emojis": "🙋 ❤️ 😋 🍕 🧑‍🤝‍🧑 📅",
}



def piece_text(enc, token_id):
    """Return one token as readable text, or as raw bytes if it is only part of a character."""
    raw = enc.decode_single_token_bytes(token_id)
    try:
        return repr(raw.decode("utf-8"))
    except UnicodeDecodeError:
        return str(raw)


def main():
    enc = tiktoken.get_encoding("cl100k_base")          
    rows = []

    for name, text in TEXTS.items():
        token_ids = enc.encode(text)
        tokens = len(token_ids)
        words = len(text.split())
        num_bytes = len(text.encode("utf-8"))

        print(f"\n=== {name} ===")
        print(f"Text:   {text}")
        print(f"Words: {words}   Tokens: {tokens}   UTF-8 bytes: {num_bytes}")
        print("Pieces:", " | ".join(piece_text(enc, t) for t in token_ids))

        rows.append((name, words, tokens, num_bytes, tokens / words))

    print("\n=== Summary (cl100k_base) ===")
    print(f"{'Type':<8} {'Words':>5} {'Tokens':>6} {'Bytes':>5} {'Tokens/word':>11}")
    for name, words, tokens, num_bytes, per_word in rows:
        print(f"{name:<8} {words:>5} {tokens:>6} {num_bytes:>5} {per_word:>11.2f}")

    costliest = max(rows, key=lambda row: row[4])
    print(f"\nMost tokens per word: {costliest[0]} ({costliest[4]:.2f})")

    new_enc = tiktoken.get_encoding("o200k_base")
    print("\n=== Bonus: cl100k_base (GPT-4) vs o200k_base (GPT-4o) ===")
    for name, text in TEXTS.items():
        old_count = len(enc.encode(text))
        new_count = len(new_enc.encode(text))
        print(f"{name:<8} {old_count:>3} -> {new_count:>3} tokens")


if __name__ == "__main__":
    main()

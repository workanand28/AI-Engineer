# Day 3: Token Lab with `tiktoken`

**Date:** 10 December 2026

**Goal:** Tokenize the same sentence in English, Hindi, Python code and emojis, count the tokens and look at the pieces, and work out which one costs the most and why.

**Result:** [token_lab.py](token_lab.py) splits each version of *"I love eating pizza with my friends on Sunday"* into tokens with the GPT-4 tokenizer (`cl100k_base`). It prints every token piece and the tokens per word, then compares the counts with the newer GPT-4o tokenizer (`o200k_base`).

## Day 3 in short

- An LLM never sees letters or words, only **tokens**: pieces of text, each with a number (its ID).
- The same meaning can cost very different amounts. In English it took **10 tokens**, and in Hindi **59**.
- English is cheap because the tokenizer learned its pieces mostly from English text. Hindi and emojis get split into tiny pieces, sometimes only **half a letter**.
- One emoji can be many tokens. 🧑‍🤝‍🧑 alone took **13**.
- The tokenizer matters too. The newer GPT-4o tokenizer needed only **18** tokens for the same Hindi sentence.

## Contents

1. [How to run](#how-to-run)
2. [The script, step by step](#the-script-step-by-step)
3. [Results](#results)
4. [Which one costs the most, and why?](#which-one-costs-the-most-and-why)
5. [5 findings](#5-findings)
6. [Transformer Explainer](#transformer-explainer)
7. [Proof: terminal output](#proof-terminal-output)

## How to run

You need Python 3.10 or newer (I used Python 3.14 and `tiktoken` 0.13).

```powershell
cd Day-03
pip install tiktoken
python token_lab.py
```

The first run needs internet: `tiktoken` downloads each tokenizer's word list once and then keeps a copy.

## The script, step by step

### 1. The same sentence, four ways

```python
TEXTS = {
    "English": "I love eating pizza with my friends on Sunday.",
    "Hindi": "मुझे रविवार को अपने दोस्तों के साथ पिज़्ज़ा खाना पसंद है।",
    "Python": 'if day == "Sunday": love(eat("pizza", with_=my_friends))',
    "Emojis": "🙋 ❤️ 😋 🍕 🧑‍🤝‍🧑 📅",
}
```

A **word** is anything between spaces (`text.split()`). The emojis have spaces between them, so each emoji counts as one word.

### 2. Load a tokenizer and encode the text

```python
enc = tiktoken.get_encoding("cl100k_base")
token_ids = enc.encode(text)
tokens = len(token_ids)
```

- `get_encoding()` loads a tokenizer. It has to be saved in a variable: my first try called `tiktoken.encode(text)`, which doesn't exist, because `encode()` belongs to the tokenizer you load.
- `encode()` returns a list of numbers, one per token. **Token count = length of that list.**

### 3. Show each token piece

```python
raw = enc.decode_single_token_bytes(token_id)
try:
    return repr(raw.decode("utf-8"))
except UnicodeDecodeError:
    return str(raw)
```

- `decode_single_token_bytes()` gives the raw bytes of one token.
- If those bytes make a whole character, I print it as text. `repr()` puts quotes around it, so a leading space is easy to see: `' love'`.
- If a token is only **part of a character**, the bytes can't be turned into text, so I print the bytes, such as `b'\xe0\xa4'`. Using `enc.decode([token_id])` instead would print a `�`.

### 4. Windows printing

```python
sys.stdout.reconfigure(encoding="utf-8")
```

Hindi and emojis can crash `print()` on Windows when the output goes to a file or another program instead of the terminal. This line makes Python always print UTF-8.

## Results

GPT-4 tokenizer (`cl100k_base`):

| Type | Words | Tokens | UTF-8 bytes | Tokens per word |
|---|---|---|---|---|
| English | 9 | 10 | 46 | **1.11** |
| Hindi | 11 | 59 | 151 | **5.36** |
| Python | 6 | 17 | 56 | **2.83** |
| Emojis | 6 | 26 | 45 | **4.33** |

GPT-4 vs GPT-4o tokenizer:

| Type | `cl100k_base` (GPT-4) | `o200k_base` (GPT-4o) |
|---|---|---|
| English | 10 | 10 |
| Hindi | 59 | **18** |
| Python | 17 | 18 |
| Emojis | 26 | 19 |

## Which one costs the most, and why?

**Hindi.** It needed 5.36 tokens per word, about 5 times as many as English (1.11). The whole sentence took 59 tokens against English's 10. APIs charge per token, so the same message costs about **6 times as much** in Hindi, and it also fills the model's context window faster.

Why:

1. **The tokenizer learned from mostly English text.** It works by byte-pair encoding (BPE): it starts with single bytes and joins the pairs it sees most often in its training text into bigger pieces. Common English words such as `' pizza'` and `' friends'` became single tokens.
2. **Hindi letters are bigger in bytes.** An English letter is 1 byte in UTF-8, and a Devanagari letter is 3 bytes. The Hindi sentence is 151 bytes against English's 46.
3. **Few Hindi pieces were learned,** so many Hindi tokens are a single letter or even half of one. On average a Hindi token covered only **2.6 bytes, less than one letter**. An English token covered 4.6 bytes, almost a whole word.

Emojis come second (4.33 tokens per word) for the same reason: each emoji is 4 or more bytes, and most emojis were never joined into a single token.

## 5 findings

1. **English is the cheapest: about 1 token per word.** A common English word, including the space in front of it, is one token: `'I' | ' love' | ' eating' | ' pizza' ...`. 9 words took 10 tokens (the full stop is the tenth).

2. **The same meaning cost about 6 times as much in Hindi.** 59 tokens against 10. Many pieces are half a letter, such as `b'\xe0\xa4'`. This happens because the tokenizer learned its pieces mostly from English text and Hindi letters take 3 bytes each.

3. **One emoji isn't one token.** 🧑‍🤝‍🧑 took 13 tokens on its own, because it's really three emojis (🧑 🤝 🧑) joined by two invisible "joiner" characters. ❤️ took 2 tokens: the heart plus an invisible character that tells the computer to draw it in colour.

4. **Spaces and symbols are part of the tokens.** `Sunday` is the token `' Sunday'` in the English sentence but `'Sunday'` in the Python line, because there it comes after a quote instead of a space. The same word can be different tokens. Code also splits at symbols: `'(e' | 'at'`, `'_='`, `'))'`, which is why Python took 2.83 tokens per word.

5. **The cost depends on the model's tokenizer, not only on the text.** The newer GPT-4o tokenizer has about twice as many pieces (200k instead of 100k), including far more Hindi ones. It cut Hindi from 59 tokens to 18 and emojis from 26 to 19, left English at 10, and made Python one token longer. The same text can cost different amounts with different models.

## Transformer Explainer

[Transformer Explainer](https://poloclub.github.io/transformer-explainer/) runs a small GPT-2 model in the browser and shows how likely each possible next token is.

*To do: type a sentence, watch how the next-token probabilities change, and write down 3 observations here.*

1. *(to add)*
2. *(to add)*
3. *(to add)*

## Proof: terminal output

```text
=== English ===
Text:   I love eating pizza with my friends on Sunday.
Words: 9   Tokens: 10   UTF-8 bytes: 46
Pieces: 'I' | ' love' | ' eating' | ' pizza' | ' with' | ' my' | ' friends' | ' on' | ' Sunday' | '.'

=== Hindi ===
Text:   मुझे रविवार को अपने दोस्तों के साथ पिज़्ज़ा खाना पसंद है।
Words: 11   Tokens: 59   UTF-8 bytes: 151
Pieces: 'म' | 'ु' | b'\xe0\xa4' | b'\x9d' | 'े' | b' \xe0\xa4' | b'\xb0' | b'\xe0\xa4' | b'\xb5' | b'\xe0\xa4\xbf\xe0\xa4' | b'\xb5' | b'\xe0\xa4\xbe\xe0\xa4' | b'\xb0' | ' क' | 'ो' | b' \xe0\xa4' | b'\x85' | 'प' | 'न' | 'े' | b' \xe0\xa4' | b'\xa6' | 'ो' | 'स' | b'\xe0\xa5\x8d\xe0\xa4' | b'\xa4' | 'ो' | 'ं' | ' क' | 'े' | ' स' | b'\xe0\xa4\xbe\xe0\xa4' | b'\xa5' | ' प' | b'\xe0\xa4\xbf\xe0\xa4' | b'\x9c' | b'\xe0\xa4' | b'\xbc' | '्' | b'\xe0\xa4' | b'\x9c' | b'\xe0\xa4' | b'\xbc' | 'ा' | b' \xe0\xa4' | b'\x96' | b'\xe0\xa4\xbe\xe0\xa4' | b'\xa8' | 'ा' | ' प' | 'स' | 'ं' | b'\xe0\xa4' | b'\xa6' | ' ह' | b'\xe0\xa5' | b'\x88' | b'\xe0\xa5' | b'\xa4'

=== Python ===
Text:   if day == "Sunday": love(eat("pizza", with_=my_friends))
Words: 6   Tokens: 17   UTF-8 bytes: 56
Pieces: 'if' | ' day' | ' ==' | ' "' | 'Sunday' | '":' | ' love' | '(e' | 'at' | '("' | 'pizza' | '",' | ' with' | '_=' | 'my' | '_friends' | '))'

=== Emojis ===
Text:   🙋 ❤️ 😋 🍕 🧑‍🤝‍🧑 📅
Words: 6   Tokens: 26   UTF-8 bytes: 45
Pieces: b'\xf0\x9f' | b'\x99' | b'\x8b' | ' ❤' | '️' | b' \xf0\x9f\x98' | b'\x8b' | b' \xf0\x9f' | b'\x8d' | b'\x95' | b' \xf0\x9f' | b'\xa7' | b'\x91' | b'\xe2\x80' | b'\x8d' | b'\xf0\x9f' | b'\xa4' | b'\x9d' | b'\xe2\x80' | b'\x8d' | b'\xf0\x9f' | b'\xa7' | b'\x91' | b' \xf0\x9f' | b'\x93' | b'\x85'

=== Summary (cl100k_base) ===
Type     Words Tokens Bytes Tokens/word
English      9     10    46        1.11
Hindi       11     59   151        5.36
Python       6     17    56        2.83
Emojis       6     26    45        4.33

Most tokens per word: Hindi (5.36)

=== Bonus: cl100k_base (GPT-4) vs o200k_base (GPT-4o) ===
English   10 ->  10 tokens
Hindi     59 ->  18 tokens
Python    17 ->  18 tokens
Emojis    26 ->  19 tokens
```

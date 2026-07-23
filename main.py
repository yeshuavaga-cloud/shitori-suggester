from flask import Flask, render_template_string, request, jsonify, session
import os
import requests
import random

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', os.urandom(24).hex())

# Don't download the word list - use a built-in one for faster startup
FALLBACK_WORDS = [
    "apple", "arrow", "amazing", "amuse", "aunt", "autumn",
    "banana", "bring", "bully", "boring", "butter",
    "cat", "carry", "curly", "cabin", "column",
    "dog", "dizzy", "during", "dolphin", "damn",
    "eagle", "early", "evening", "elm",
    "fox", "fairly", "flying", "fun",
    "grape", "grumpy", "going", "gym",
    "hat", "happily", "hiking", "hymn",
    "ivy", "icky", "icing", "iguana",
    "jelly", "jumping", "jazz",
    "kite", "kindly", "king", "kiln",
    "lemon", "lovely", "loving", "limn",
    "mango", "merrily", "morning", "moth",
    "nest", "nicely", "nothing", "nylon",
    "orange", "only", "opening", "oryx",
    "pear", "partly", "playing", "pox",
    "quick", "quietly", "queuing", "quartz",
    "rose", "rarely", "running", "reflex",
    "sun", "silly", "singing", "syntax",
    "tree", "truly", "talking", "tux",
    "umbrella", "urgently", "using",
    "violet", "vaguely", "visiting",
    "water", "wisely", "walking", "wax",
    "xylophone", "xerox",
    "yellow", "yearly", "yelling", "yolk",
    "zebra", "zealously", "zooming",
]

# Load words directly (no download)
word_set = {w.lower() for w in FALLBACK_WORDS}
print(f"Loaded {len(word_set)} words.")

SPECIAL_ENDINGS = ['x', 'ly', 'ing', 'mn']

def match_special_ending(word):
    """Return the special ending a word matches, or None."""
    for end in SPECIAL_ENDINGS:
        if word.endswith(end):
            return end
    return None

# [Keep the exact same HTML variable here - it's too long to repeat]
# Copy your HTML = """...""" from your current code

@app.route('/')
def home():
    return render_template_string(HTML)

@app.route('/suggest')
def suggest():
    prefix = request.args.get('prefix', '').strip().lower()
    is_next = request.args.get('next', 'false').lower() == 'true'

    if len(prefix) < 1 or not prefix.isalpha():
        return jsonify({'suggestions': [], 'total': 0})

    used = set(session.get('used', []))
    shown = set(session.get('shown', []))

    if not is_next:
        shown = set()

    candidates = [w for w in word_set if w.startswith(prefix) and w not in used and w not in shown]

    groups = {end: [] for end in SPECIAL_ENDINGS}
    other = []
    for w in candidates:
        end = match_special_ending(w)
        if end:
            groups[end].append(w)
        else:
            other.append(w)

    for lst in groups.values():
        random.shuffle(lst)
    random.shuffle(other)

    picked = []
    for end in SPECIAL_ENDINGS:
        for w in groups[end]:
            picked.append(w)
            if len(picked) == 5:
                break
        if len(picked) == 5:
            break

    for w in other:
        if len(picked) == 5:
            break
        picked.append(w)

    suggestions = [
        {'word': w, 'special': match_special_ending(w), 'ending': match_special_ending(w)}
        for w in picked
    ]

    shown.update(picked)
    session['shown'] = list(shown)

    return jsonify({'suggestions': suggestions, 'total': len(candidates)})

@app.route('/use', methods=['POST'])
def use_word():
    data = request.get_json(silent=True) or {}
    word = data.get('word', '').strip().lower()
    used = session.get('used', [])
    if word and word not in used:
        used.append(word)
        session['used'] = used
    return jsonify({'status': 'used', 'lastLetter': word[-1] if word else '', 'usedCount': len(used)})

@app.route('/undo', methods=['POST'])
def undo():
    used = session.get('used', [])
    if used:
        removed = used.pop()
        session['used'] = used
        shown = session.get('shown', [])
        if removed in shown:
            shown.remove(removed)
            session['shown'] = shown
        return jsonify({'status': 'undone', 'word': removed, 'usedCount': len(used)})
    return jsonify({'status': 'nothing', 'usedCount': 0})

@app.route('/reset', methods=['POST'])
def reset():
    session['used'] = []
    session['shown'] = []
    return jsonify({'status': 'reset'})

@app.route('/used')
def get_used():
    return jsonify({'words': session.get('used', [])})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)
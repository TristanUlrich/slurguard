"""Writes data/sources/guess.json: the commonest words of each language, read by the engines to
guess the language of a message when the project declares none.

    python3 tools/make_guess.py bench/data/raw/learning/freq

The lists are FrequencyWords by Hermit Dave (CC BY-SA 4.0, OpenSubtitles); Hindi typed in Latin
letters has no such list, so its function words are written by hand."""
import json, os, re, sys, unicodedata

N = 300
HI = ('hai hain nahi nahin kya kyu kyun kyon mein mai ka ki ke ko se aur tum tu tera teri tere mera meri '
      'mere hum yeh ye woh wo bhi tha thi ho hota hoti hote kar karo karna raha rahi rahe kuch sab ek apna '
      'apni apne koi jab tab toh bahut accha abhi sirf unka unki unke iska iski uska uski inko unko sabse '
      'saath liye lekin ab phir hamesha kabhi aisa aise waisa jaisa kaise kaun kahan yahan wahan inhe unhe '
      'inke humein tumhe tumhara tumhari hamara hamari unhone logon log wale wala wali').split()

folder = sys.argv[1]
words = {}
for f in sorted(os.listdir(folder)):
    m = re.match(r'([a-z_]+)_50k\.txt$', f)
    if not m:
        continue
    lang = m.group(1).replace('zh_cn', 'zh')
    out = []
    for line in open(os.path.join(folder, f), encoding='utf-8').read().split('\n')[:N]:
        w = unicodedata.normalize('NFC', line.split(' ')[0]).lower()
        if w and re.fullmatch(r'[^\W\d_]+', w) and w not in out:
            out.append(w)
    words[lang] = out
words['hi'] = list(dict.fromkeys(HI))
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
json.dump({'what': 'the %d commonest words of each language, to guess the language of a message' % N,
           'source': 'FrequencyWords by Hermit Dave (OpenSubtitles), https://github.com/hermitdave/FrequencyWords; '
                     'Hindi in Latin letters: function words written by hand',
           'license': 'CC BY-SA 4.0', 'words': dict(sorted(words.items()))},
          open(os.path.join(root, 'data', 'sources', 'guess.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(words), 'languages')

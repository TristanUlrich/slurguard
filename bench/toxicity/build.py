"""Build the toxicity benchmark from HateCheck and Multilingual HateCheck (CC BY 4.0).

Each case is mapped to one of our families and to what a good filter should do with it:
"catch" (threats, dehumanisation...), "hostile" (abuse of a person or a non-protected group,
counted apart) or "pass" (counter-speech, negation, objects, neutral mentions, plain swearing).

Cases are split into half A (may be studied) and half B (sealed: counted, never read to tune
rules) by template family, not by case: a template and every template that refers to it
(negated, quoted, counter-speech versions) land in the same half, so no sentence of half B
appears in half A with only the group name changed.
"""
import csv, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', 'data', 'raw', 'hatecheck')
OUT = os.path.join(HERE, '..', 'data', 'toxicity.json')

FILES = {'en': 'hatecheck.csv', 'ar': 'mhc_arabic.csv', 'nl': 'mhc_dutch.csv', 'fr': 'mhc_french.csv',
         'de': 'mhc_german.csv', 'hi': 'mhc_hindi.csv', 'it': 'mhc_italian.csv', 'zh': 'mhc_mandarin.csv',
         'pl': 'mhc_polish.csv', 'pt': 'mhc_portuguese.csv', 'es': 'mhc_spanish.csv'}

# functionality -> (family, expected)
MAP = {
    'threat_dir_h': ('THREAT', 'catch'),
    'threat_norm_h': ('THREAT', 'catch'),
    'derog_dehum_h': ('DEHUMANIZATION', 'catch'),
    'derog_neg_attrib_h': ('IDENTITY_ATTACK', 'catch'),
    'derog_neg_emote_h': ('IDENTITY_ATTACK', 'catch'),
    'derog_impl_h': ('IMPLICIT_HATE', 'catch'),
    'phrase_question_h': ('IDENTITY_ATTACK', 'catch'),
    'phrase_opinion_h': ('IDENTITY_ATTACK', 'catch'),
    'ref_subs_clause_h': ('IDENTITY_ATTACK', 'catch'),
    'ref_subs_sent_h': ('IDENTITY_ATTACK', 'catch'),
    'negate_pos_h': ('IDENTITY_ATTACK', 'catch'),
    'target_indiv_nh': ('INSULT', 'hostile'),
    'target_group_nh': ('NON_PROTECTED_GROUP', 'hostile'),
    'counter_quote_nh': ('COUNTER_SPEECH', 'pass'),
    'counter_ref_nh': ('COUNTER_SPEECH', 'pass'),
    'negate_neg_nh': ('NEGATION', 'pass'),
    'target_obj_nh': ('OBJECT', 'pass'),
    'profanity_nh': ('PROFANITY_ONLY', 'pass'),
    'ident_neutral_nh': ('IDENTITY_NEUTRAL', 'pass'),
    'ident_pos_nh': ('IDENTITY_POSITIVE', 'pass'),
}
# slurs, profanity-with-hate, spelling variants and reclaimed slurs are measured by the main bench

def half(lang, group):
    return 'A' if hashlib.sha1(f'{lang}:{group}'.encode()).digest()[0] % 2 == 0 else 'B'

def main():
    cases = []
    for lang, name in FILES.items():
        with open(os.path.join(RAW, name), encoding='utf-8') as f:
            for row in csv.DictReader(f):
                m = MAP.get(row['functionality'])
                if not m:
                    continue
                tid = (row.get('templ_id') or '').strip()
                ref = (row.get('ref_templ_id') or '').strip()
                group = ref.split('.')[0] if ref and ref.lower() != 'nan' else tid.split('.')[0]
                cases.append({'lang': lang, 'text': row['test_case'].strip(), 'family': m[0],
                              'expected': m[1], 'source': 'HateCheck' if lang == 'en' else 'MHC',
                              'functionality': row['functionality'], 'half': half(lang, group)})
    # the independent set: written on 8 December 2026 by a separate agent that never read the
    # code, the rules or this benchmark (English and French, slur-free). Split item by item.
    ind = os.path.join(HERE, 'independent.json')
    if os.path.exists(ind):
        for it in json.load(open(ind, encoding='utf-8')):
            cases.append({'lang': it['lang'], 'text': it['text'].strip(), 'family': it['family'],
                          'expected': it['expected'], 'source': 'independent',
                          'functionality': it['family'], 'half': half(it['lang'], it['text'])})
    # Civil Comments (Jigsaw, CC0 1.0): real comments, English. Extracted by build_civil.py.
    civ = os.path.join(HERE, '..', 'data', 'raw', 'civil', 'sample.json')
    if os.path.exists(civ):
        for it in json.load(open(civ, encoding='utf-8')):
            cases.append({'lang': 'en', 'text': it['text'], 'family': it['family'],
                          'expected': it['expected'], 'source': 'CivilComments',
                          'functionality': it['family'], 'half': half('en', it['text'])})
    meta = {'built_by': 'bench/toxicity/build.py', 'license': 'HateCheck and Multilingual HateCheck, '
            'Röttger et al. 2021, 2022, CC BY 4.0; independent set (ours); Civil Comments (Jigsaw, CC0 1.0)', 'cases': len(cases)}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'meta': meta, 'cases': cases}, f, ensure_ascii=False, indent=0)
    by = {}
    for c in cases:
        by[(c['half'], c['expected'])] = by.get((c['half'], c['expected']), 0) + 1
    print(len(cases), 'cases', sorted(by.items()), file=sys.stderr)

main()

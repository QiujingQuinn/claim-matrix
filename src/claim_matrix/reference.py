"""Synthetic reference check; Python 3, standard library only.
Run: python validate_claim_matrix.py
No retrieval, semantic verifier, external platform or real company data.
Reviewed evidence links and approved sets are supplied human judgments.
"""
import json
from copy import deepcopy
from datetime import date
from pathlib import Path


def day(s):
    return date.fromisoformat(s)


def current(row, at):
    return day(row['valid_from']) <= day(at) < day(row['valid_to_exclusive'])


def key(row):
    return row['claim_id'], row['version']


def gate(data, claim, market, scope, at, channel_fields):
    k = key(claim)
    # Fail closed if the supplied version is absent, duplicated, or differs
    # from the registered snapshot. Production storage must enforce immutability.
    registered = [row for row in data['claims'] if key(row) == k]
    if len(registered) != 1 or registered[0] != claim:
        return 'invalid_claim_version'
    q = claim['qualifiers']
    # Exact scope only; unknowns are not wildcards. This is a current snapshot.
    if not market or not scope or q['market'] != market or q['channel_scope'] != scope:
        return 'scope_mismatch'
    if not current(q, at):
        return 'not_current'
    if claim['status'] != 'verified' or claim['publication_status'] != 'approved' or not claim['disclosable']:
        return 'not_approved'
    if day(at) >= day(claim['next_review_at']):
        return 'review_due'
    if any(key(x) == k and x['state'] == 'open' for x in data['conflicts']):
        return 'conflict'
    links = [x for x in data['claim_evidence'] if key(x) == k]
    # Conservative: a matching contradiction or unresolved matching link stops release.
    if any(x['scope_match'] and (not x['reviewed'] or x['support_status'] in {'refutes', 'unknown'}) for x in links):
        return 'review_required'
    required = set(claim['required_parts'])
    if not required <= set(channel_fields):
        return 'qualifier_loss'
    evidence = {x['evidence_id']: x for x in data['evidence']}
    eligible = {x['evidence_id']: x for x in links
                if x['reviewed'] and x['scope_match'] and x['support_status'] in {'supports','partial'}
                and x['evidence_id'] in evidence
                and evidence[x['evidence_id']]['available']
                and evidence[x['evidence_id']].get('locator')
                and evidence[x['evidence_id']]['access_scope'] == 'public'
                and current(evidence[x['evidence_id']], at)}
    for group in data['approved_sets']:
        ids = set(group['evidence_ids'])
        if key(group) != k or not group['jointly_sufficient'] or not ids or not ids <= eligible.keys():
            continue
        covered = set().union(*(set(eligible[i]['covers']) for i in ids))
        if required <= covered:
            return 'allow'
    return 'insufficient_public_evidence'


def affected(data, cid, version):
    return sorted({(x['content_id'], x['content_version']) for x in data['publications']
                   if key(x) == (cid, version)})


def origin_count(data, cid, version):
    ev = {x['evidence_id']: x for x in data['evidence']}
    # Origin groups are known common origins, not proof of independence across groups.
    return len({ev[x['evidence_id']]['origin_group'] for x in data['claim_evidence']
                if key(x) == (cid, version) and x['support_status'] == 'supports'
                and x['reviewed'] and x['scope_match']})


def run(data):
    a,b,c,d = data['claims']
    at = data['as_of']
    def check(row, market='M1', snapshot=data, fields=None, when=at, scope='direct'):
        return gate(snapshot, row, market, scope, when,
                    row['required_parts'] if fields is None else fields)
    tests = []
    def expect(label, actual, expected):
        if actual != expected:
            raise AssertionError(f'{label}: {actual!r} != {expected!r}')
        tests.append(label)
    expect('M1 warranty', check(a), 'allow')
    expect('M2 warranty', check(b, 'M2'), 'allow')
    expect('wrong market', check(a, 'M2'), 'scope_mismatch')
    expect('unknown market', check(a, None), 'scope_mismatch')
    expect('wrong sales scope', check(a, scope='reseller'), 'scope_mismatch')
    expect('joint evidence', check(c), 'allow')
    expect('unsupported leadership', check(d), 'not_approved')
    expect('lost test condition', check(c, fields=[f for f in c['required_parts'] if f != 'test_profile']), 'qualifier_loss')
    x = deepcopy(data); x['approved_sets'][-1]['jointly_sufficient'] = False
    expect('unapproved joint inference', check(c, snapshot=x), 'insufficient_public_evidence')
    x = deepcopy(data); x['evidence'][3]['access_scope'] = 'internal'
    expect('private protocol', check(c, snapshot=x), 'insufficient_public_evidence')
    x = deepcopy(data); x['evidence'][3]['available'] = False
    expect('missing protocol', check(c, snapshot=x), 'insufficient_public_evidence')
    x = deepcopy(data); x['conflicts'].append({'claim_id':'CL-01','version':1,'state':'open'})
    expect('open conflict', check(a, snapshot=x), 'conflict')
    x = deepcopy(data); x['claim_evidence'].append({'claim_id':'CL-01','version':1,'evidence_id':'EV-06','scope_match':True,'reviewed':True,'support_status':'refutes','covers':[]})
    expect('contradictory evidence', check(a, snapshot=x), 'review_required')
    expect('review deadline', check(a, when='2026-12-20'), 'review_due')
    expect('exclusive validity endpoint', check(a, when='2027-01-01'), 'not_current')
    x = deepcopy(a); x['version'] = 2
    snap = deepcopy(data); snap['claims'].append(x)
    expect('no inherited approval of evidence', check(x, snapshot=snap), 'insufficient_public_evidence')
    expect('syndication origin', origin_count(data,'CL-01',1), 1)
    expect('reverse dependencies', affected(data,'CL-01',1), [('FAQ-M1',1),('WEB-M1',1)])
    expect('unreferenced version', affected(data,'CL-01',2), [])
    expect('lost unit', check(a, fields=[f for f in a['required_parts'] if f != 'unit']), 'qualifier_loss')
    expect('lost subject', check(a, fields=[f for f in a['required_parts'] if f != 'entity']), 'qualifier_loss')
    x = deepcopy(data); x['evidence'][3]['valid_to_exclusive'] = at
    expect('expired protocol', check(c, snapshot=x), 'insufficient_public_evidence')
    x = deepcopy(data); x['claim_evidence'][-1]['scope_match'] = False
    expect('wrong-scope protocol', check(c, snapshot=x), 'insufficient_public_evidence')
    x = deepcopy(a); x['value'] = 99
    expect('altered value under same version', check(x), 'invalid_claim_version')
    x = deepcopy(a); x['version'] = 999
    expect('unregistered claim version', check(x), 'invalid_claim_version')
    x = deepcopy(data); x['claims'].append(deepcopy(a))
    expect('duplicate claim version', check(a, snapshot=x), 'invalid_claim_version')
    expect('lost predicate', check(a, fields=[f for f in a['required_parts'] if f != 'predicate']), 'qualifier_loss')
    expect('lost value', check(a, fields=[f for f in a['required_parts'] if f != 'value']), 'qualifier_loss')
    expect('lost measured modality', check(c, fields=[f for f in c['required_parts'] if f != 'modality']), 'qualifier_loss')
    x = deepcopy(data); x['claims'][0]['disclosable'] = False
    expect('disclosure revoked', check(x['claims'][0], snapshot=x), 'not_approved')
    x = deepcopy(data); x['claim_evidence'][-1]['covers'].remove('test_profile')
    expect('incomplete joint coverage', check(c, snapshot=x), 'insufficient_public_evidence')
    x = deepcopy(data); x['evidence'][3]['locator'] = ''
    expect('missing evidence locator', check(c, snapshot=x), 'insufficient_public_evidence')
    expect('baseline candidate pass count', sum(check(r, market=r['qualifiers']['market']) == 'allow' for r in data['claims']), 3)
    for label in tests:
        print('PASS:', label)
    print(f'{len(tests)} synthetic assertions passed.')


if __name__ == '__main__':
    run(json.loads(Path(__file__).with_name('claim-matrix.synthetic.json').read_text(encoding='utf-8')))

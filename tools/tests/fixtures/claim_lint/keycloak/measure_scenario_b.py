# -*- coding: utf-8 -*-
"""How the scenario B Keycloak fixtures of #19 were made (issuer-side payload schema of KC_AT and IDT). Not run by CI
(CI reads the stored files: .github/workflows/claims.yml and tools/tests/test_claim_lint_render.py).

Needs a throw-away Keycloak 26.8.0 in dev mode whose admin password is "admin" (as measure.py), for example:

  docker run -d --name jcg19-kc -p 28080:8080 -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \
      -e KC_BOOTSTRAP_ADMIN_PASSWORD=admin quay.io/keycloak/keycloak:26.8.0 start-dev
  python tools/tests/fixtures/claim_lint/keycloak/measure_scenario_b.py --out <dir> --today YYYY-MM-DD
  docker rm -f jcg19-kc

Steps (standard library only, the helpers of measure.py):
 1. create realm corp from scenario-b-corp.import.json (random client secret and user password set here), log erin in
    to the client portal with authorization code + PKCE S256 (I01 of scenario B), refresh once (I02), and write the
    decoded AT, ID token and refreshed AT (header and payload only, no compact token, no signature)
 2. the deliberately polluted case: the same client shifted on the server as an administrator might do it (Full Scope
    Allowed on, the realm's default client scopes profile, email and roles added), logged in again. Its AT carries
    claims that the registry does not declare for KC_AT, and the issuer schema must reject it
 The output files are copied into this directory by hand after review.
 Last run: see the issued_on of scenario-b-corp.at.json (Docker Desktop, port 28080).
"""
import argparse
import json
import os
import secrets
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from measure import admin_token, call, code_flow, fixture, recreate_realm  # noqa: E402

REALM = 'corp'
CLIENT = 'portal'
USER = 'erin'
OPERATION_SCOPES = ('orders.read', 'ledger.read', 'ledger.post', 'docs.read', 'payslip.read')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='http://localhost:28080')
    ap.add_argument('--out', required=True)
    ap.add_argument('--today', required=True, help='YYYY-MM-DD written into the fixtures')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    base = a.base
    at = admin_token(base)
    with open(os.path.join(HERE, 'scenario-b-corp.import.json'), encoding='utf-8') as f:
        rep = json.load(f)
    rep.pop('_note', None)
    secret = secrets.token_urlsafe(24)
    password = secrets.token_urlsafe(16) + 'Aa1!'
    rep['clients'][0]['secret'] = secret
    rep['users'][0]['credentials'] = [{'type': 'password', 'value': password, 'temporary': False}]
    recreate_realm(base, at, rep)
    s, _, b = call('GET', f'{base}/admin/realms/{REALM}/clients?clientId={CLIENT}', token=at)
    web = json.loads(b)[0]
    for op in OPERATION_SCOPES:   # one client scope per operation of KC_AT (claims.yaml C-scope), default scopes of portal
        s, _, b = call('POST', f'{base}/admin/realms/{REALM}/client-scopes', token=at, data={
            'name': op, 'protocol': 'openid-connect', 'attributes': {'include.in.token.scope': 'true', 'display.on.consent.screen': 'false'}})
        assert s == 201, (op, s, b)
    s, _, b = call('GET', f'{base}/admin/realms/{REALM}/client-scopes', token=at)
    ids = {c['name']: c['id'] for c in json.loads(b)}
    for op in OPERATION_SCOPES:
        s, _, b = call('PUT', f'{base}/admin/realms/{REALM}/clients/{web["id"]}/default-client-scopes/{ids[op]}', token=at)
        assert s == 204, (op, s, b)
    tokens = code_flow(base, REALM, CLIENT, secret, USER, password)
    s, _, b = call('POST', f'{base}/realms/{REALM}/protocol/openid-connect/token', auth=(CLIENT, secret),
                   form={'grant_type': 'refresh_token', 'refresh_token': tokens['refresh_token']})
    assert s == 200, b
    refreshed = json.loads(b)
    s, _, b = call('GET', f'{base}/admin/serverinfo', token=at)
    version = json.loads(b)['systemInfo']['version']
    note = (f'Issued on {a.today} by a throw-away Keycloak {version} container (start-dev, image quay.io/keycloak/keycloak:26.8.0, '
            'Docker Desktop) with realm corp created from tools/tests/fixtures/claim_lint/keycloak/scenario-b-corp.import.json '
            '(scenario B, templates/examples/scenario-b), user erin, client portal, authorization code + PKCE S256 '
            '(measure_scenario_b.py). Only the decoded header and payload are kept (no compact token, no signature); the signing '
            'key existed only in that container, which was removed.')
    files = {
        'scenario-b-corp.at.json': fixture(tokens['access_token'], note + ' KC_AT of I01.', a.today),
        'scenario-b-corp.idt.json': fixture(tokens['id_token'], note + ' IDT of I01.', a.today),
        'scenario-b-corp.at-refresh.json': fixture(refreshed['access_token'], note + ' KC_AT of the refresh (I02).', a.today),
    }
    # 2. the polluted case: Full Scope Allowed on and the default scopes profile, email, roles added to portal
    s, _, b = call('GET', f'{base}/admin/realms/{REALM}/clients?clientId={CLIENT}', token=at)
    web = json.loads(b)[0]
    web['fullScopeAllowed'] = True
    s, _, b = call('PUT', f'{base}/admin/realms/{REALM}/clients/{web["id"]}', token=at, data=dict(web, protocolMappers=None))
    assert s == 204, b
    s, _, b = call('GET', f'{base}/admin/realms/{REALM}/client-scopes', token=at)
    ids = {c['name']: c['id'] for c in json.loads(b)}
    for n in ('profile', 'email', 'roles'):
        s, _, b = call('PUT', f'{base}/admin/realms/{REALM}/clients/{web["id"]}/default-client-scopes/{ids[n]}', token=at)
        assert s == 204, (n, s, b)
    shifted = code_flow(base, REALM, CLIENT, secret, USER, password)
    files['scenario-b-corp-polluted.at.json'] = fixture(
        shifted['access_token'], note.replace('(measure_scenario_b.py).', '(measure_scenario_b.py), then shifted on the server: Full '
                                              'Scope Allowed on and the default client scopes profile, email and roles added to portal. '
                                              'Deliberately polluted: the issuer schema of KC_AT must reject it.') + ' KC_AT of I01.', a.today)
    for k, v in files.items():
        with open(os.path.join(a.out, k), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(v, f, ensure_ascii=False, indent=1)
            f.write('\n')
    print('scenario B: wrote', ', '.join(files), '(Keycloak', version + ')')


if __name__ == '__main__':
    main()

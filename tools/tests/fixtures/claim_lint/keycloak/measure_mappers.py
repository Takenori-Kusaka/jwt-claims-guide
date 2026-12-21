# -*- coding: utf-8 -*-
"""How the mapper fixtures of p03-custom-claim-injection.R2 and p04-case-and-characters.R4 were made (PR #122). Not run
by CI (CI reads the stored files: tools/tests/test_core_misc_pass2.py).

Needs a throw-away Keycloak 26.8.0 in dev mode with the throwing mapper of throwing-mapper/ (built by its build.sh):

  docker run -d --name jcg122-kc -p 28080:8080 -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \
      -e KC_BOOTSTRAP_ADMIN_PASSWORD=admin \
      -v <dir>/jcg-throwing-mapper.jar:/opt/keycloak/providers/jcg-throwing-mapper.jar:ro \
      quay.io/keycloak/keycloak:26.8.0 start-dev
  python tools/tests/fixtures/claim_lint/keycloak/measure_mappers.py --out <dir> --today YYYY-MM-DD --container jcg122-kc
  docker rm -f jcg122-kc

Realm "mappers" (created here), user alice with the user-profile attribute tenantId = "t1", direct access grants
(resource owner password; the mappers run the same way as for the code flow). Three confidential clients:
 1. mp-reserved: Hardcoded claim mappers whose Token Claim Name is a registered name (sub, aud, azp, iss, jti, exp,
    scope, typ), one under a reserved name (iss.sub), and an ordinary one (plan). Writes the AT and ID token.
 2. mp-case: User Attribute mappers for tenantId (exact), tenantid and TENANTID. Writes the AT.
 3. mp-throw: the throwing mapper (jcg-throwing-mapper, always throws in setClaim). Writes the status and body of the
    token endpoint, and the server log lines of the failure and of the ignored reserved names (docker logs).
Only the decoded header and payload of the tokens are kept (no compact token, no signature).
Last run: 2026-12-21, quay.io/keycloak/keycloak:26.8.0 (sha256:27b3230f...) on Docker Desktop, port 28080.
"""
import argparse
import json
import os
import secrets
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from measure import admin_token, call, decode, fixture, recreate_realm  # noqa: E402

REALM = 'mappers'
RESERVED = {'sub': 'mapper-sub', 'aud': 'mapper-aud', 'azp': 'mapper-azp', 'iss': 'mapper-iss', 'jti': 'mapper-jti',
            'exp': 'mapper-exp', 'scope': 'mapper-scope', 'typ': 'mapper-typ', 'iss.sub': 'mapper-iss-sub',
            'plan': 'gold'}
CASE = {'tenant_exact': 'tenantId', 'tenant_lower': 'tenantid', 'tenant_upper': 'TENANTID'}


def hardcoded(name, value):
    return {'name': f'hc-{name}', 'protocol': 'openid-connect', 'protocolMapper': 'oidc-hardcoded-claim-mapper',
            'config': {'claim.name': name, 'claim.value': value, 'jsonType.label': 'String',
                       'access.token.claim': 'true', 'id.token.claim': 'true', 'userinfo.token.claim': 'false',
                       'introspection.token.claim': 'true'}}


def user_attribute(claim, attribute):
    return {'name': f'ua-{claim}', 'protocol': 'openid-connect', 'protocolMapper': 'oidc-usermodel-attribute-mapper',
            'config': {'user.attribute': attribute, 'claim.name': claim, 'jsonType.label': 'String',
                       'access.token.claim': 'true', 'id.token.claim': 'false', 'userinfo.token.claim': 'false',
                       'introspection.token.claim': 'true'}}


THROW = {'name': 'throwing', 'protocol': 'openid-connect', 'protocolMapper': 'jcg-throwing-mapper',
         'config': {'access.token.claim': 'true', 'id.token.claim': 'false', 'userinfo.token.claim': 'false',
                    'introspection.token.claim': 'true'}}


def password_grant(base, client, secret, password):
    return call('POST', f'{base}/realms/{REALM}/protocol/openid-connect/token', auth=(client, secret),
                form={'grant_type': 'password', 'username': 'alice', 'password': password, 'scope': 'openid'})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='http://localhost:28080')
    ap.add_argument('--out', required=True)
    ap.add_argument('--today', required=True, help='YYYY-MM-DD written into the fixtures')
    ap.add_argument('--container', help='docker container name, to copy the server log lines of the run')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    base = a.base
    at = admin_token(base)
    sec = {c: secrets.token_urlsafe(24) for c in ('mp-reserved', 'mp-case', 'mp-throw')}
    password = secrets.token_urlsafe(16) + 'Aa1!'
    clients = [{'clientId': c, 'publicClient': False, 'secret': s, 'directAccessGrantsEnabled': True,
                'standardFlowEnabled': False, 'protocolMappers': m}
               for c, s, m in (('mp-reserved', sec['mp-reserved'], [hardcoded(k, v) for k, v in RESERVED.items()]),
                               ('mp-case', sec['mp-case'], [user_attribute(k, v) for k, v in CASE.items()]),
                               ('mp-throw', sec['mp-throw'], [THROW]))]
    recreate_realm(base, at, {'realm': REALM, 'enabled': True, 'clients': clients})
    # tenantId declared in the user profile (26.x stores no undeclared attribute by default)
    s, _, b = call('GET', f'{base}/admin/realms/{REALM}/users/profile', token=at)
    assert s == 200, b
    up = json.loads(b)
    up['attributes'].append({'name': 'tenantId', 'displayName': 'tenantId', 'multivalued': False,
                             'permissions': {'view': ['admin'], 'edit': ['admin']}})
    s, _, b = call('PUT', f'{base}/admin/realms/{REALM}/users/profile', token=at, data=up)
    assert s == 200, (s, b)
    s, _, b = call('POST', f'{base}/admin/realms/{REALM}/users', token=at,
                   data={'username': 'alice', 'enabled': True, 'email': 'alice@example.com', 'emailVerified': True,
                         'firstName': 'alice', 'lastName': 'Test', 'attributes': {'tenantId': ['t1']},
                         'credentials': [{'type': 'password', 'value': password, 'temporary': False}]})
    assert s == 201, b
    s, _, b = call('GET', f'{base}/admin/realms/{REALM}/users?username=alice&exact=true', token=at)
    stored_attributes = json.loads(b)[0].get('attributes')
    s, _, b = call('GET', f'{base}/admin/serverinfo', token=at)
    version = json.loads(b)['systemInfo']['version']
    note = (f'Issued on {a.today} by a throw-away Keycloak {version} container (start-dev) with realm {REALM} created by '
            'tools/tests/fixtures/claim_lint/keycloak/measure_mappers.py, user alice, resource owner password grant. '
            'Only the decoded header and payload are kept (no compact token, no signature); the signing key existed '
            'only in that container, which was removed.')
    files = {}
    s, _, b = password_grant(base, 'mp-reserved', sec['mp-reserved'], password)
    assert s == 200, b
    t = json.loads(b)
    files['mapper-reserved.at.json'] = fixture(t['access_token'], note + ' Client mp-reserved (Hardcoded claim mappers '
                                               'named ' + ', '.join(RESERVED) + '). Access token.', a.today)
    files['mapper-reserved.idt.json'] = fixture(t['id_token'], note + ' Client mp-reserved. ID token.', a.today)
    s, _, b = password_grant(base, 'mp-case', sec['mp-case'], password)
    assert s == 200, b
    files['mapper-case.at.json'] = fixture(json.loads(b)['access_token'], note + ' Client mp-case (User Attribute '
                                           'mappers: ' + ', '.join(f'{k} <- {v}' for k, v in CASE.items()) +
                                           '; the stored attribute is tenantId). Access token.', a.today)
    s, _, b = password_grant(base, 'mp-throw', sec['mp-throw'], password)
    try:
        body = json.loads(b)
    except ValueError:
        body = b[:300]
    if isinstance(body, dict):
        body = {k: v for k, v in body.items() if k not in ('access_token', 'refresh_token', 'id_token')} | \
               ({'access_token_issued': True} if 'access_token' in json.loads(b) else {})
    logs = []
    if a.container:
        r = subprocess.run(['docker', 'logs', a.container], capture_output=True, text=True, encoding='utf-8',
                           errors='replace')
        for line in (r.stdout + r.stderr).splitlines():
            if 'jcg-throwing-mapper' in line or 'non-modifiable' in line or 'Uncaught server error' in line:
                logs.append(line.strip()[:400])
    files['mapper-probe.json'] = {
        '_note': f'Measured on {a.today} with Keycloak {version} (start-dev) by measure_mappers.py. setup: the mappers '
                 'sent (client secrets and the password are random and not kept). throwing_mapper: the token endpoint '
                 'answer for client mp-throw, whose only mapper is jcg-throwing-mapper (throwing-mapper/'
                 'ThrowingMapper.java, always throws IllegalStateException in setClaim). server_log: the lines of the '
                 'container log that name the throwing mapper, a non-modifiable claim or an uncaught error.',
        'keycloak_version': version,
        'setup': {'reserved': RESERVED, 'case': CASE, 'stored_user_attributes': stored_attributes},
        'throwing_mapper': {'status': s, 'body': body},
        'server_log': logs,
    }
    for k, v in files.items():
        with open(os.path.join(a.out, k), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(v, f, ensure_ascii=False, indent=1)
            f.write('\n')
    print(json.dumps({k: (json.loads(v['payload_json']) if 'payload_json' in v else v) for k, v in files.items()},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())

import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from sandbox import AZURE, WORK, api, check, output, request

FIXTURE = Path(__file__).resolve().parent.parent / 'fixtures/versions.json'
VERSIONS = WORK / 'secret-versions.json'
SECRET = 'configuration'


def base():
    vault = output('vault')
    check((WORK / 'arm-verified').read_text() == vault, 'vault not verified through ARM')
    return AZURE + '/' + vault + '-keyvault'


def secret_url(version=''):
    suffix = '/' + version if version else ''
    return base() + '/secrets/' + SECRET + suffix + '?api-version=7.4'


def deleted_url(recover=False):
    suffix = '/recover' if recover else ''
    return base() + '/deletedsecrets/' + SECRET + suffix + '?api-version=7.4'


def version_from(response):
    uri = urlsplit(response['id'])
    expected = '/secrets/' + SECRET + '/'
    check(uri.scheme == 'https' and uri.netloc == output('vault') + '.vault.azure.net'
          and uri.path.startswith(expected) and not uri.query and not uri.fragment,
          'unexpected secret identifier')
    version = uri.path[len(expected):]
    check(re.fullmatch('[a-f0-9]{32}', version) is not None, 'unexpected secret version')
    return version


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def run(phase):
    values = json.loads(FIXTURE.read_text())
    if phase == 'healthy':
        versions = []
        for value in values:
            created = api('PUT', secret_url(), {'value': value})
            versions.append(version_from(created))
        check(len(set(versions)) == 2, 'expected two distinct secret versions')
        VERSIONS.write_text(json.dumps(versions))
        for version, value in zip(versions, values):
            check(digest(api('GET', secret_url(version))['value']) == digest(value), 'version digest mismatch')
        yield 'versions-readable'
    elif phase == 'incident':
        versions = json.loads(VERSIONS.read_text())
        status, _, _ = request('DELETE', secret_url())
        check(status == 200, f'secret delete returned HTTP {status}')
        check(request('GET', secret_url())[0] == 404, 'deleted secret is still active')
        check(request('GET', deleted_url())[0] == 200, 'deleted secret not found')
        yield 'secret-soft-deleted'
        api('POST', deleted_url(recover=True))
        check(request('GET', deleted_url())[0] == 404, 'deleted copy still present after recovery')
        for version, value in zip(versions, values):
            check(digest(api('GET', secret_url(version))['value']) == digest(value), 'recovered digest mismatch')
        yield 'versions-recovered'
    else:
        raise ValueError('expected healthy or incident')


def cleanup():
    if not (WORK / 'arm-verified').exists():
        return
    active = request('GET', secret_url())[0]
    check(active in (200, 404), f'secret cleanup read returned HTTP {active}')
    if active == 200:
        status = request('DELETE', secret_url())[0]
        check(status == 200, f'secret cleanup delete returned HTTP {status}')
    deleted = request('GET', deleted_url())[0]
    check(deleted in (200, 404), f'deleted-secret cleanup read returned HTTP {deleted}')
    if deleted == 200:
        status = request('DELETE', deleted_url())[0]
        check(status == 204, f'secret purge returned HTTP {status}')
    check(request('GET', secret_url())[0] == 404 and request('GET', deleted_url())[0] == 404,
          'secret cleanup left active or deleted data')


if __name__ == '__main__':
    for step in run(sys.argv[1]):
        print(step, flush=True)

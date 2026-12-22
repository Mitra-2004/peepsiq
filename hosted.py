"""Private, per-browser SQLite snapshots for the hosted synthetic demo."""
import gzip
import logging
import re
import secrets
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

LOG = logging.getLogger(__name__)
WORKSPACE_AGE = 30 * 86400
MAX_BYTES = 8 * 1024 * 1024

class StorageError(Exception):
    pass

class Conflict(StorageError):
    pass

class BlobSnapshots:
    def __init__(self, token):
        self.token = token
        parts = token.split('_', 4) if isinstance(token, str) else []
        if len(parts) != 5 or parts[:3] != ['vercel', 'blob', 'rw'] or not parts[4]:
            raise ValueError('Invalid Blob read-write token.')
        self.store = parts[3]
        if not re.fullmatch(r'[A-Za-z0-9]+', self.store):
            raise ValueError('Invalid Blob store identifier.')

    def fetch(self, pathname):
        url = f'https://{self.store}.private.blob.vercel-storage.com/{pathname}?cache=0'
        try:
            with urlopen(Request(url, headers={'Authorization': f'Bearer {self.token}'}), timeout=12) as response:
                tag = response.headers.get('ETag')
                if not tag:
                    raise StorageError('Version missing from snapshot response.')
                with gzip.GzipFile(fileobj=response) as snapshot:
                    data = snapshot.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise StorageError('Snapshot exceeds the demo workspace limit.')
                return data, tag
        except HTTPError as error:
            if error.code == 404:
                return None, None
            LOG.warning('Snapshot read returned status %s', error.code)
            raise StorageError('Snapshot read failed.') from None
        except (OSError, EOFError):
            raise StorageError('Snapshot could not be loaded.') from None

    def save(self, pathname, data, tag):
        if len(data) > MAX_BYTES:
            raise StorageError('Snapshot exceeds the demo workspace limit.')
        headers = {
            'Authorization': f'Bearer {self.token}',
            'x-api-version': '13',
            'x-vercel-blob-store-id': self.store,
            'x-api-blob-request-id': secrets.token_hex(16),
            'x-api-blob-request-attempt': '0',
            'x-vercel-blob-access': 'private',
            'x-add-random-suffix': '0',
            'x-allow-overwrite': '1' if tag else '0',
            'x-content-type': 'application/gzip',
            'x-cache-control-max-age': '60',
            'x-ttl-days': '30',
        }
        if tag:
            headers['x-if-match'] = tag
        url = 'https://vercel.com/api/blob/?' + urlencode({'pathname': pathname})
        request = Request(url, data=gzip.compress(data, compresslevel=3), headers=headers, method='PUT')
        try:
            with urlopen(request, timeout=12) as response:
                response.read(16384)
        except HTTPError as error:
            if error.code in (409, 412) or (error.code == 400 and b'already exists' in error.read(4096).lower()):
                raise Conflict('Workspace changed in another request. Refresh and retry.') from None
            LOG.warning('Snapshot write returned status %s', error.code)
            raise StorageError('Snapshot could not be saved.') from None
        except (URLError, OSError):
            raise StorageError('Snapshot could not be saved.') from None

"""Read-only proof linking publication events to successful site deploy runs."""
import json
import re

EVENTS = 'https://raw.githubusercontent.com/xFederiko11/gta-6/main/data/publication-events-v1.json'
RUNS = 'https://api.github.com/repos/xFederiko11/gta-6/actions/workflows/deploy-site.yml/runs'


def successful_deploy(event, fetch, cache):
    sha = event.get('source_commit', '')
    if not re.fullmatch('[0-9a-f]{40}', sha):
        return False
    if sha not in cache:
        runs = json.loads(fetch(f'{RUNS}?head_sha={sha}&status=success', 500000))
        cache[sha] = next((run['id'] for run in runs['workflow_runs']
                           if run['head_sha'] == sha and run['conclusion'] == 'success'
                           and run['head_branch'] == 'main'
                           and run['event'] in {'push', 'schedule'}), None)
    return cache[sha]


def exact_event(events, row, revision, url, cover):
    event = events.get(revision, {})
    if (event.get('state') == 'PUBLISHED_SITE' and event.get('revision') == revision
            and event.get('id') == row['id'] and event.get('url') == url
            and 'cover_sha256' in event and event['cover_sha256'] == cover):
        return event
    return None

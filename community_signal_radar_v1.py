"""Read-only evidence triage. Neither feed titles nor engagement prove a claim."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

from community_editorial_queue_v1 import safe_md, valid_candidate

AUDIENCE_THRESHOLDS = {'views': 50, 'interactions': 10}
INTERACTION_KINDS = ('reposts', 'comments', 'likes')
METRIC_KINDS = ('views', *INTERACTION_KINDS)
METRIC_MAX_AGE = timedelta(days=7)
SCHEMA = 'gta6-community-signal-pilot-v1'
HOSTS = {
    'youtube.com', 'm.youtube.com', 'youtu.be', 'reddit.com', 'old.reddit.com',
    'x.com', 'twitter.com', 'gtaforums.com', 'se7ensins.com',
    'rarethief.com', 'powerpyx.com', 'gtabase.com',
}
ID = re.compile(r'[a-z0-9][a-z0-9-]{0,79}')
VERSION = re.compile(r'\d+(?:\.\d+){1,5}')
PLATFORMS = {'PS5', 'PS5 Pro', 'Xbox Series X', 'Xbox Series S'}


def clock(value):
    stamp = datetime.fromisoformat(value)
    if stamp.utcoffset() is None:
        raise ValueError('required timezone')
    return stamp.astimezone(timezone.utc)


def source_key(url):
    """Deduplicate link aliases without turning a whole thread into several sources."""
    try:
        split = urlsplit(url)
        host = (split.hostname or '').removeprefix('www.')
        if (split.scheme != 'https' or host not in HOSTS or split.username
                or split.password or split.port not in (None, 443)
                or re.search(r'[\s<>\\()]', url)):
            return None
        path = split.path.rstrip('/')
        if host in {'youtube.com', 'm.youtube.com', 'youtu.be'}:
            vid = (parse_qs(split.query).get('v', [''])[0] if path == '/watch'
                   else path.split('/')[-1] if host == 'youtu.be' or path.startswith('/shorts/') else '')
            return ('youtube', vid) if re.fullmatch(r'[\w-]{11}', vid) else None
        if host in {'reddit.com', 'old.reddit.com'}:
            thread = re.match(r'^/r/[^/]+/comments/([a-z0-9]+)(?:/|$)', path, re.I)
            return ('reddit', thread[1].lower()) if thread else None
        if host in {'x.com', 'twitter.com'}:
            post = re.fullmatch(r'/[A-Za-z0-9_]+/status/(\d{7,25})', path)
            return ('x', post[1]) if post else None
        return (host, path.casefold()) if path else None
    except (ValueError, TypeError, AttributeError):
        return None


def audience_key(url):
    """Match the post or comment itself, not just its independent-source group."""
    key = source_key(url)
    if key and key[0] == 'reddit':
        path = urlsplit(url).path.rstrip('/')
        parts = path.split('/')
        # /r/<community>/comments/<post>/<title>/<comment>
        if len(parts) == 7 and re.fullmatch(r'[a-z0-9]+', parts[6], re.I):
            return (*key, parts[6].lower())
        if len(parts) > 6:
            return None
    return key


def verified_metric(metric, url, now):
    if not isinstance(metric, dict):
        return None
    kind, value = metric.get('kind'), metric.get('value')
    if kind not in METRIC_KINDS or type(value) is not int or value < 0:
        return None
    count_type = metric.get('count_type', 'exact')
    if count_type not in ('exact', 'at_least'):
        return None
    try:
        stamp = clock(metric['observed_utc'])
    except (KeyError, ValueError, TypeError):
        return None
    if not timedelta() <= now - stamp <= METRIC_MAX_AGE:
        return None
    key = audience_key(metric.get('url', ''))
    if key is None or key != audience_key(url):
        return None
    verified = {'kind': kind, 'value': value, 'observed_utc': stamp.isoformat(),
                'url': metric['url']}
    if count_type == 'at_least':
        verified['count_type'] = 'at_least'
    return verified


def record_metric(metrics, metric):
    if metric is None:
        return
    kind = metric['kind']
    old = metrics.get(kind)
    # Newest observation wins. At a conflicting timestamp, use the smaller
    # value and retain a lower-bound label if both values are the same.
    def priority(item):
        return (clock(item['observed_utc']), -item['value'], item.get('count_type') == 'at_least')

    if old is None or priority(metric) > priority(old):
        metrics[kind] = metric


def metrics_for(report, now, atom_views=None):
    raw = report.get('audience_metrics')
    entries = raw if isinstance(raw, list) else []
    metrics = {}
    for entry in [report.get('audience'), *entries]:
        record_metric(metrics, verified_metric(entry, report['url'], now))
    record_metric(metrics, atom_views)
    return metrics


def qualified_audience(url, metrics):
    views = metrics.get('views')
    if views is not None and views['value'] >= AUDIENCE_THRESHOLDS['views']:
        return {**views, 'url': url}
    # The signal is tied to the reviewed original's stored URL. The evidence
    # list retains the observation's URL if it used an equivalent alias.
    components = [{**metrics[kind], 'url': url} for kind in INTERACTION_KINDS if kind in metrics]
    value = sum(metric['value'] for metric in components)
    if value < AUDIENCE_THRESHOLDS['interactions']:
        return None
    joined = {'kind': 'interactions', 'value': value, 'url': url,
              'observed_utc': min(metric['observed_utc'] for metric in components),
              'components': components}
    if (len(components) < len(INTERACTION_KINDS)
            or any(metric.get('count_type') == 'at_least' for metric in components)):
        joined['count_type'] = 'at_least'
    return joined


def independent(a, b):
    return a[0] != b[0] and a[1] != b[1] and a[2] != b[2]


def score(topic, digest, now):
    if not ID.fullmatch(topic['id']) or not topic['claim'].strip():
        raise ValueError('invalid topic')
    positive, excluded, contradictions = [], [], []
    rows = [row for row in digest.get('candidates', []) if isinstance(row, dict)]
    feed_views = {}
    for lead in rows:
        key = source_key(lead.get('url', ''))
        audience = lead.get('audience')
        if (key and key[0] == 'youtube' and lead.get('tier') == 'specialist_video'
                and isinstance(audience, dict) and audience.get('origin') == 'youtube_public_atom'
                and audience.get('kind') == 'views'):
            record_metric(feed_views.setdefault(key, {}), verified_metric(audience, lead['url'], now))
    for row in topic['reports']:
        key = source_key(row.get('url', ''))
        author, origin = row.get('author_id'), row.get('origin_id')
        if not key or not all(isinstance(s, str) and ID.fullmatch(s) for s in (author, origin)):
            raise ValueError('invalid source, author or origin')
        if row.get('claim_id') != topic['id'] or row.get('first_hand') is not True:
            excluded.append(row['url'])
            continue
        if row.get('stance') == 'contradicts':
            contradictions.append(row['url'])
        elif row.get('stance') == 'supports':
            metrics = metrics_for(row, now, feed_views.get(key, {}).get('views'))
            positive.append((key, author, origin, row, metrics))
    paired = [a for a in positive if any(independent(a, b) for b in positive)]
    pair = bool(paired)
    qualifying_signal = next(filter(None, (qualified_audience(a[3]['url'], a[4]) for a in paired)), None)
    test = topic.get('reproduction') or {}
    working = (test.get('claim_id') == topic['id']
               and test.get('platform') in PLATFORMS
               and isinstance(test.get('version'), str) and VERSION.fullmatch(test['version'])
               and test.get('outcome') == 'reproduced'
               and test.get('current_version_verified') is True
               and test.get('repeatable') is True
               and isinstance(test.get('steps'), list) and bool(test['steps'])
               and all(isinstance(step, str) and step.strip() for step in test['steps'])
               and source_key(test.get('evidence_url', '')) is not None)
    if contradictions:
        status = 'RISCONTRI_CONTRASTANTI'
    elif working:
        status = 'WORKING_DA_REVISIONARE'
    elif qualifying_signal is not None:
        status = 'COMMUNITY'
    elif pair:
        status = 'REVISIONE_METRICHE'
    else:
        status = 'SEGNALAZIONE'
    # Feed matches are leads only: a title cannot attest authorship, testing or views.
    keywords = [word.casefold() for word in topic.get('lead_terms', []) if word.strip()]
    related = [row['url'] for row in rows
               if valid_candidate(row) and keywords
               and any(word in row['title'].casefold() for word in keywords)]
    return {'topic_id': topic['id'], 'claim': topic['claim'], 'status': status,
            'independent_pair': pair, 'audience_thresholds': dict(AUDIENCE_THRESHOLDS),
            'qualifying_signal': qualifying_signal,
            'evidence': [{'url': p[3]['url'], 'views': p[4].get('views', {}).get('value'),
                          'metrics': p[4]} for p in positive],
            'excluded': excluded, 'contradictions': contradictions,
            'unreviewed_leads': list(dict.fromkeys(related))[:10],
            'official': False, 'auto_publish': False}


def build(pilot, digest, now):
    if pilot.get('schema') != SCHEMA or digest.get('schema') != 'gta6-research-digest-v1':
        raise ValueError('invalid input schema')
    if now.utcoffset() is None:
        raise ValueError('required timezone')
    decisions = [score(topic, digest, now) for topic in pilot['topics']]
    ids = {x['topic_id'] for x in decisions}
    if len(ids) != len(decisions):
        raise ValueError('duplicate topic IDs')
    return {'schema': 'gta6-community-signal-review-v1', 'auto_publish': False,
            'generated_utc': now.isoformat(), 'decisions': decisions}


def render(result):
    names = {'views': 'visualizzazioni', 'reposts': 'repost', 'comments': 'commenti', 'likes': 'like',
             'interactions': 'interazioni'}
    lines = ['', '## Radar Community · pilota di revisione', '',
             'Community: due testimonianze indipendenti e, su una delle due, almeno '
             f"{AUDIENCE_THRESHOLDS['views']} visualizzazioni oppure "
             f"{AUDIENCE_THRESHOLDS['interactions']} interazioni (repost + commenti + like). "
             'Non sommiamo contatori tra post o piattaforme, né visualizzazioni con interazioni. '
             'Ammettiamo solo i contatori osservati. Nessun articolo o post automatico.', '']

    def label(metric):
        prefix = 'almeno ' if metric.get('count_type') == 'at_least' else ''
        return f"{prefix}{metric['value']} {names[metric['kind']]}"

    for row in result['decisions']:
        # No unreviewed content or raw quotes in the public editorial issue.
        signal = row['qualifying_signal']
        signal_text = ''
        if signal:
            detail = label(signal)
            if signal['kind'] == 'interactions':
                components = signal['components']
                detail = (label(components[0]) if len(components) == 1
                          else detail + ' (' + ' + '.join(map(label, components)) + ')')
            signal_text = f' · Soglia raggiunta: {detail}'
        lines += [f"- **{row['status']}** · {safe_md(row['claim'])} · "
                  f"Coppia indipendente: {'sì' if row['independent_pair'] else 'no'}{signal_text} · "
                  f"Piste non revisionate: {len(row['unreviewed_leads'])}."]
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser()
    for flag in ('pilot', 'digest', 'output', 'append'):
        parser.add_argument('--' + flag, type=Path, required=True)
    args = parser.parse_args()
    result = build(json.loads(args.pilot.read_text(encoding='utf-8')),
                   json.loads(args.digest.read_text(encoding='utf-8')),
                   datetime.now(timezone.utc))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with args.append.open('a', encoding='utf-8') as file:
        file.write(render(result))


if __name__ == '__main__':
    main()

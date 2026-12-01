import unittest,copy
from datetime import datetime,timezone
from unittest.mock import patch
import reddit_community_v1 as c
from test_reddit_intake_v1 import issue

NOW=datetime(2026,12,1,20,tzinfo=timezone.utc)
def rows(n=12):
 return [issue(body=f'Reddit source: https://www.reddit.com/r/GTA6/comments/abc{i:04}/',createdAt='2026-12-01T19:00:00Z',url=f'https://github.com/xFederiko11/federiko-gta-playstation-bot/issues/{1000+i}') for i in range(n)]
class Community(unittest.TestCase):
 def state(self):
  return {'interactions':{},'days':{},'post_reviews':{},'communities':{'gta6':{'url':'https://www.reddit.com/r/GTA6/about/rules/','status':'unavailable'}}}
 def test_durable_daily_budget_and_manual_suppression(self):
  s=self.state();first=c.opportunities(rows(),NOW,s);self.assertEqual(len(first),10)
  saved=copy.deepcopy(s);self.assertEqual([x['post_id'] for x in c.opportunities(list(reversed(rows())),NOW,saved)],[x['post_id'] for x in first])
  post=first[0]['reddit_url'];key=c.identity(post)
  c.confirm(s,post,post+'slug/comment123/','xFederiko11',NOW)
  second=c.opportunities(rows(),NOW,s);self.assertEqual(len(second),9)
  self.assertNotIn(key,[x['post_id'] for x in second]);self.assertEqual(len(s['days']['2026-12-01']),10)
  with self.assertRaises(ValueError):c.confirm(s,post,'https://evil.test/'+key,'xFederiko11',NOW)
 def test_copy_requires_current_explicit_reviews_and_escapes_text(self):
  s=self.state();self.assertFalse(c.opportunities(rows(1),NOW,s)[0]['copy_allowed'])
  s['communities']['gta6'].update(status='reviewed',comments_allowed=True,reviewed_by='xFederiko11',checked_on='2026-12-01',evidence='Manual inspection of rules permalink')
  r=c.opportunities(rows(1),NOW,s)[0];s['post_reviews'][r['post_id']]={'context_read':True,'reviewed_by':'xFederiko11','checked_on':'2026-12-01','post_url':r['reddit_url'],'text':'Which patch? </textarea><script>alert(1)</script>'}
  r=c.opportunities(rows(1),NOW,s)[0];self.assertTrue(r['copy_allowed']);self.assertIn('&lt;/textarea&gt;',c.render([r]))
  s['post_reviews'][r['post_id']]['text']='Visit https://promotion.test';self.assertFalse(c.opportunities(rows(1),NOW,s)[0]['copy_allowed'])
 def test_mixed_communities_require_explicit_game(self):
  from reddit_intake_v1 import parse_issue,canonical_url
  for sub in c.NAMES:
   url=f'https://www.reddit.com/r/{sub}/comments/abcdef/'
   self.assertIsNotNone(canonical_url(url))
   if sub.lower() not in c.DEDICATED:
    self.assertIsNone(parse_issue(issue(body='Reddit source: '+url,title='[REDDIT-LEAD] GTA Online money glitch',createdAt='2026-12-01T19:00:00Z'),NOW))
 def test_no_copy_when_rules_expire(self):
  s=self.state();s['communities']['gta6'].update(status='reviewed',comments_allowed=True,reviewed_by='xFederiko11',checked_on='2026-09-01',evidence='old')
  self.assertFalse(c.opportunities(rows(1),NOW,s)[0]['copy_allowed'])

 def test_verified_link_cache_does_not_consume_network_budget(self):
  from reddit_intake_v1 import expand_cached_links,select
  incoming=rows(38);cache={}
  for i,r in enumerate(incoming):
   short='https://ift.tt/abc'+str(i);r['body']='Reddit source: '+short
   cache[short]={'target':f'https://www.reddit.com/r/GTA6/comments/abc{i:04}/'}
  resolver=unittest.mock.Mock(side_effect=AssertionError('cached URL must not be fetched'))
  result=expand_cached_links(incoming,cache,resolver)
  resolver.assert_not_called();self.assertTrue(all('ift.tt' not in r['body'] for r in result))

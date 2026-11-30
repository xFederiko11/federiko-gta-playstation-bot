import unittest
from datetime import datetime,timezone
from unittest.mock import patch
import patch_social_v1 as p
from infographic_policy_v1 import eligible
class PatchGate(unittest.TestCase):
 def test_durable_dedupe(self):
  row=p.item();now=datetime(2026,11,30,19,tzinfo=timezone.utc)
  self.assertTrue(eligible(row,{'entries':{}},now))
  for status in ['sent','attempted','uncertain','rejected']:
   self.assertFalse(eligible(row,{'entries':{row['key']:{**row,'status':status}}},now))
 def test_fail_closed_queue_and_tamper(self):
  class Bad:
   def verify_destination(self):raise ValueError('unavailable')
  self.assertFalse(p.queue_clear(Bad()))
  self.assertFalse(p.live({**p.item(),'cover_sha256':'0'*64},datetime.now(timezone.utc)))
 def test_no_mutation_on_held_queue(self):
  with patch.object(p,'live',return_value=True),patch.object(p,'queue_clear',return_value=False):
   self.assertIsNone(p.candidate({'entries':{}},datetime(2026,11,30,19,tzinfo=timezone.utc)))

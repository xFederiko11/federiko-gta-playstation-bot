"""Offline original diagram and final Buffer barrier tests."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
from unittest.mock import patch,Mock
import infographic_cards_v1 as inf
import infographic_policy_v1 as p

NOW=datetime(2026,11,29,18,tzinfo=timezone.utc)

class InfographicTests(unittest.TestCase):
    def setUp(self):
        self.card=next(iter(inf.load().values()))
        self.item=p.item_for(self.card)

    def test_exact_card_budget_and_review_window(self):
        cards=inf.load()
        self.assertEqual({c["id"] for c in cards.values()}, {
            "waink-tracker-check-v1",
            "sfide-due-traguardi-v1",
            "meditazione-progressi-v1",
            "taxi-supplemento-v1",
            "poligoni-conteggio-ori-v1",
        })
        digests=set()
        for c in cards.values():
            item=p.item_for(c)
            self.assertEqual(item["media_mode"],p.MODE)
            self.assertEqual(len(item["cover_sha256"]),64)
            digests.add(item["cover_sha256"])
            self.assertIsNone(item["thread"])
            self.assertTrue(p.in_review(c,NOW))
            self.assertFalse(p.in_review(c,NOW+timedelta(days=30)))
        self.assertEqual(len(digests),len(cards))

    def test_dedup_and_evergreen_gap(self):
        empty={"entries":{}}
        self.assertTrue(p.eligible(self.item,empty,NOW))
        for row in ({"infographic_id":self.item["infographic_id"]},
                    {"cover_sha256":self.item["cover_sha256"]},
                    {"url":self.item["url"],"status":"uncertain"},
                    {"url":self.item["url"],"status":"sent","reserved_utc":NOW.isoformat()},
                    {"media_mode":p.MODE,"reserved_utc":NOW.isoformat(),"status":"sent"}):
            self.assertFalse(p.eligible(self.item,{"entries":{"older":row}},NOW))
        self.assertTrue(p.eligible(self.item,{"entries":{"old":{"url":self.item["url"],
              "status":"sent","reserved_utc":(NOW-timedelta(days=8)).isoformat()}}},NOW))
        with patch.object(p,"live_matches",return_value=True):
            result=p.candidate(empty,NOW)
            self.assertEqual(result,self.item)
            self.assertIsNone(p.candidate(empty,NOW+timedelta(days=30)))

    def test_page_contract_and_exact_jpeg(self):
        c,i=self.card,self.item
        from html import escape
        meta={"gta6:cover-kind":"original_illustration","gta6:cover-sha256":i["cover_sha256"],
              "gta6:infographic-id":c["id"],"gta6:infographic-revision":i["infographic_revision"]}
        html='<link rel="canonical" href="'+i["url"]+'">'
        html+='<meta property="og:image" content="'+i["media_url"]+'"><meta name="twitter:image" content="'+i["media_url"]+'">'
        html+='<meta property="og:image:alt" content="'+escape(inf.LABEL+": "+c["headline"]+". Non screenshot di gameplay.",quote=True)+'">'
        html+="".join('<meta name="'+k+'" content="'+v+'">' for k,v in meta.items())
        html+='<h1>Guida</h1><figure data-article-cover="shared-social"><img src="'+i["media_url"]+'" width="1200" height="630"></figure>'
        parser=p.DiagramCover();parser.feed(html)
        self.assertTrue(parser.matches(c,i))
        for bad in (html.replace("original_illustration","official_game_photo"),
                    html.replace(i["cover_sha256"],"0"*64),
                    html.replace(i["infographic_revision"],"0"*64)):
            parser=p.DiagramCover();parser.feed(bad)
            self.assertFalse(parser.matches(c,i))
        response=Mock(status_code=200,url=i["url"])
        response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
        response.iter_content.return_value=[html.encode()]
        http=Mock();http.get.return_value=response
        with patch.object(p,"probe_cover_digest",return_value=False):
            self.assertFalse(p.live_matches(c,i,session=http))
        with patch.object(p,"probe_cover_digest",return_value=True):
            self.assertTrue(p.live_matches(c,i,session=http))

    def test_reservation_and_mutation_require_exact_copy_single_asset(self):
        row=dict(self.item,status="attempted",run_id="test-diagram")
        msg={"text":row["text"],"assets":[{"image":{"url":row["media_url"]}}]}
        with TemporaryDirectory() as temp,patch.object(p,"STATE",Path(temp)/"ledger.json"),patch.dict("os.environ",{"GITHUB_RUN_ID":"test-diagram"}),patch.object(p,"live_matches",return_value=True):
            p.STATE.write_text(json.dumps({"entries":{row["key"]:row}}),encoding="utf-8")
            self.assertTrue(p.verify_entry(row,NOW))
            self.assertTrue(p.message_allowed(msg,now=NOW))
            for bad in (dict(msg,text=msg["text"]+"!"),dict(msg,assets=[]),
                        dict(msg,assets=[{"image":{"url":"https://example.test/x.jpg"}}]),
                        dict(msg,assets=msg["assets"]*2)):
                self.assertFalse(p.message_allowed(bad,now=NOW))
            self.assertFalse(p.verify_entry(dict(row,thread=["a","b"]),NOW))
            self.assertFalse(p.verify_entry(dict(row,cover_sha256="0"*64),NOW))
            row["status"]="sent"
            p.STATE.write_text(json.dumps({"entries":{row["key"]:row}}),encoding="utf-8")
            self.assertFalse(p.message_allowed(msg,now=NOW))

if __name__=="__main__":unittest.main()

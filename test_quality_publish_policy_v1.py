"""2026-11-23 launch retirement and owner-approved X quality/frequency policy."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import unittest

from quality_publish_policy_v1 import (
    verified_urgent,ordinary_hours,report,
    ORDINARY_LIMIT_POSTS_24H,ORDINARY_LIMIT_MESSAGES_24H,URGENT_LIMIT_24H)
from launch_cadence_v1 import active as old_launch_active
from editorial_director_v142 import allowed,read_reservations,note_monitor_attempt

UTC=timezone.utc

def stamp(hour,minute=0,day=23):
    return datetime(2026,11,day,hour,minute,tzinfo=UTC)

class QualityFirstPolicyTests(unittest.TestCase):
    def test_times_and_reporting(self):
        self.assertEqual(ORDINARY_LIMIT_POSTS_24H,5)
        self.assertEqual(ORDINARY_LIMIT_MESSAGES_24H,12)
        self.assertEqual(URGENT_LIMIT_24H,2)
        self.assertFalse(old_launch_active(stamp(8)))
        self.assertFalse(ordinary_hours(stamp(5,59)))
        self.assertTrue(ordinary_hours(stamp(6)))
        self.assertTrue(ordinary_hours(stamp(21,59)))
        self.assertFalse(ordinary_hours(stamp(22)))
        p=report(stamp(14))
        self.assertEqual(p["ordinary_window"],"07:00-23:00")
        self.assertEqual(p["ordinary_goal_posts"],[2,5])
        self.assertEqual(p["ordinary_post_cap_rolling_24h"],5)
        self.assertEqual(p["ordinary_message_safety_cap_rolling_24h"],12)
        self.assertIs(p["filler_posts"],False)
        self.assertIs(p["automatic_external_replies"],False)

    def test_urgent_source_and_topic_both_required(self):
        base={"trust":"official",
              "source_url":"https://www.rockstargames.com/newswire/article/abc/",
              "title":"GTA VI hotfix for reported crash"}
        self.assertTrue(verified_urgent(base))
        self.assertFalse(verified_urgent({**base,"trust":"community"}))
        self.assertFalse(verified_urgent({**base,"source_url":"https://rockstargames.com.fake.example/patch"}))
        self.assertFalse(verified_urgent({**base,"title":"GTA VI wallpaper gallery available"}))
        self.assertFalse(verified_urgent({**base,"source_url":"http://www.rockstargames.com/newswire/patch"}))

    def test_ordinary_messages_not_buffer_records_and_spacing(self):
        now=stamp(13)
        with TemporaryDirectory() as temp,patch.dict("os.environ",{"EDITORIAL_DIRECTOR_V142_ENABLED":"true"}):
            directory=Path(temp)
            self.assertEqual(allowed(stamp(5,59),root=directory),(False,"outside_ordinary_07_23_rome"))
            self.assertEqual(allowed(now,root=directory),(True,"quality_ordinary_ready"))
            entries={}
            for k,hr in enumerate((7,9,11)):
                entries[str(k)]={"reserved_utc":stamp(hr).isoformat(),
                                 "thread":["Main post","Useful cited reply"],"status":"sent"}
            (directory/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":entries}))
            self.assertEqual(sum(x["units"] for x in read_reservations(directory)),6)
            self.assertEqual(allowed(now,root=directory),(True,"quality_ordinary_ready"))
            # Five original two-message threads are allowed; the sixth is blocked.
            for k,hr in enumerate((13,15),start=3):
                entries[str(k)]={"reserved_utc":stamp(hr).isoformat(),
                                 "thread":["Main post","Useful cited reply"],"status":"sent"}
            (directory/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":entries}))
            self.assertEqual(allowed(stamp(19),root=directory),(False,"global_five_post_cap"))
            for k in ("3","4"):
                entries.pop(k)
            (directory/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":entries}))
            entries.pop("2")
            (directory/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":entries}))
            self.assertEqual(allowed(stamp(10,20),root=directory),(False,"ordinary_minimum_gap"))
            # Four prior threads (ten messages) leave one original but only two message units.
            for k,hr in enumerate((3,5),start=3):
                entries[str(k)]={"reserved_utc":stamp(hr).isoformat(),
                                 "thread":["Main post","Useful cited reply","Additional context"],"status":"sent"}
            (directory/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":entries}))
            self.assertEqual(allowed(now,root=directory,units=4),(False,"ordinary_twelve_message_safety_cap"))
            for k in ("3","4"):
                entries.pop(k)
            (directory/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":entries}))
            self.assertEqual(allowed(now,root=directory,units=2),(True,"quality_ordinary_ready"))

    def test_official_breaking_has_sub_limit_and_no_spam_bypass(self):
        event={"trust":"official",
               "source_url":"https://support.rockstargames.com/articles/new-hotfix",
               "title":"GTA VI patch hotfix"}
        with TemporaryDirectory() as temp,patch.dict("os.environ",{"EDITORIAL_DIRECTOR_V142_ENABLED":"true"}):
            root=Path(temp)
            self.assertEqual(allowed(stamp(5),root=root,kind="official_breaking"),(False,"outside_ordinary_07_23_rome"))
            self.assertEqual(allowed(stamp(6),root=root,kind="official_breaking"),(True,"verified_official_breaking"))
            note_monitor_attempt(event,stamp(6),root=root,kind="official_breaking")
            self.assertEqual(allowed(stamp(7,59),root=root,kind="official_breaking"),
                             (False,"verified_breaking_minimum_gap"))
            self.assertEqual(allowed(stamp(8),root=root,kind="official_breaking"),
                             (True,"verified_official_breaking"))
            with patch.dict("os.environ",{"GITHUB_RUN_ID":"different"}):
                note_monitor_attempt(event,stamp(8),root=root,kind="official_breaking")
            self.assertEqual(allowed(stamp(10),root=root,kind="official_breaking"),
                             (False,"verified_breaking_safety_cap"))
            self.assertEqual(allowed(stamp(13),root=root),(True,"quality_ordinary_ready"))
            with self.assertRaisesRegex(ValueError,"Unverified event"):
                note_monitor_attempt({**event,"trust":"community"},stamp(7),root=root,
                                     kind="official_breaking")
            with self.assertRaisesRegex(ValueError,"Invalid X message"):
                note_monitor_attempt(event,stamp(7),root=root,units=0)


    def test_local_day_and_original_post_budget(self):
        from editorial_autopilot_v137 import editorial_day_slots
        now=stamp(6,30,day=24)  # 07:30 Rome; previous UTC day
        recent={"rome-today":{"reserved_utc":stamp(23,15,day=23).isoformat(),"status":"sent"},
                "rome-yesterday":{"reserved_utc":stamp(20,30,day=23).isoformat(),"status":"sent"}}
        self.assertEqual(editorial_day_slots(recent,now),(1,5))

    def test_rolling_24h_limits_post_not_only_local_day(self):
        with TemporaryDirectory() as temp,patch.dict("os.environ",{"EDITORIAL_DIRECTOR_V142_ENABLED":"true"}):
            root=Path(temp)
            items={str(i):{"reserved_utc":(stamp(13)-timedelta(hours=23-i*3)).isoformat(),
                           "status":"sent","thread":["First","Second"]}
                   for i in range(6)}
            (root/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":items}))
            self.assertEqual(allowed(stamp(13),root=root),(False,"global_five_post_cap"))

    def test_news_and_ordinary_share_cap_even_when_only_four_ordinary(self):
        with TemporaryDirectory() as temp,patch.dict("os.environ",{"EDITORIAL_DIRECTOR_V142_ENABLED":"true"}):
            root=Path(temp)
            entries={str(i):{"reserved_utc":stamp(hour).isoformat(),"status":"sent",
                             "kind":"official_breaking" if i==0 else "ordinary"}
                     for i,hour in enumerate((6,8,10,12,14))}
            (root/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":entries}))
            self.assertEqual(allowed(stamp(16),root=root),(False,"global_five_post_cap"))
            self.assertEqual(allowed(stamp(16),root=root,kind="official_breaking"),(False,"global_five_post_cap"))
            entries["4"]["status"]="rejected"
            (root/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":entries}))
            self.assertTrue(allowed(stamp(16),root=root,kind="official_breaking")[0])

    def test_ordinary_gap_blocks_quiet_hour_updates(self):
        with TemporaryDirectory() as tmp,patch.dict("os.environ",{"EDITORIAL_DIRECTOR_V142_ENABLED":"true"}):
            root=Path(tmp)
            (root/"editorial-autopilot-v137.json").write_text(json.dumps({"entries":{
                "one":{"reserved_utc":stamp(14).isoformat(),"status":"uncertain"}
            }}))
            self.assertEqual(allowed(stamp(15),root=root),(False,"ordinary_minimum_gap"))
            self.assertEqual(allowed(stamp(16),root=root),(True,"quality_ordinary_ready"))
            self.assertEqual(allowed(stamp(22),root=root),(False,"outside_ordinary_07_23_rome"))

class SharedEvergreenTests(unittest.TestCase):
    def test_cross_family_twenty_hours_and_delivery_excludes_only_itself(self):
        from editorial_director_v142 import evergreen_allowed
        from quality_publish_policy_v1 import is_evergreen
        now=stamp(13,day=30)
        families=[{"source":source} for source in (
            "Guide GTA VI Italia","Rilanci GTA VI Italia","Infografiche GTA VI Italia",
            "PowerPyx Tips","Trofei GTA VI")]
        families.append({"media_mode":"approved_original_infographic"})
        for family in families:
            self.assertTrue(is_evergreen(family))
            with self.subTest(family=family),TemporaryDirectory() as temp:
                root=Path(temp)
                row={**family,"status":"sent","reserved_utc":(now-timedelta(hours=20)).isoformat()}
                path=root/"editorial-autopilot-v137.json"
                path.write_text(json.dumps({"entries":{"older":row}}))
                self.assertEqual(evergreen_allowed(now,root=root),(True,"evergreen_ready"))
                row["completed_utc"]=(now-timedelta(hours=20)+timedelta(seconds=1)).isoformat()
                path.write_text(json.dumps({"entries":{"older":row}}))
                self.assertEqual(evergreen_allowed(now,root=root),(False,"evergreen_twenty_hour_gap"))
                self.assertEqual(evergreen_allowed(now,root=root,exclude=(path.name,"older")),(True,"evergreen_ready"))
                # A second workflow's gallery also consumes the same capacity.
                (root/"special-campaign-v139.json").write_text(json.dumps({"entries":{
                    "gallery":{"kind":"gallery","status":"scheduled","reserved_utc":now.isoformat()}}}))
                self.assertFalse(evergreen_allowed(now,root=root,exclude=(path.name,"older"))[0])

    def test_uncertain_failures_missing_times_and_news_are_separate(self):
        from editorial_director_v142 import evergreen_allowed
        now=stamp(13,day=30)
        with TemporaryDirectory() as temp,patch.dict("os.environ",{"EDITORIAL_DIRECTOR_V142_ENABLED":"true"}):
            root=Path(temp);path=root/"editorial-autopilot-v137.json"
            for status in ("uncertain","error","attempted","accepted_pending","reserved","held_evergreen_gap"):
                with self.subTest(status=status):
                    row={"source":"Guide GTA VI Italia","status":status,
                         "reserved_utc":(now-timedelta(hours=3)).isoformat()}
                    path.write_text(json.dumps({"entries":{"older":row}}))
                    self.assertEqual(evergreen_allowed(now,root=root),
                                     (False,"evergreen_twenty_hour_gap" if status=="held_evergreen_gap" else "evergreen_unresolved_delivery"))
                    if status!="held_evergreen_gap":
                        row["reserved_utc"]=(now-timedelta(days=8)).isoformat()
                        path.write_text(json.dumps({"entries":{"older":row}}))
                        self.assertEqual(evergreen_allowed(now,root=root),(False,"evergreen_unresolved_delivery"))
                    # Source news follows its own 120-minute gap, never the evergreen gap.
                    self.assertEqual(allowed(now,root=root),(True,"quality_ordinary_ready"))
                    row.pop("reserved_utc")
                    path.write_text(json.dumps({"entries":{"older":row}}))
                    self.assertEqual(evergreen_allowed(now,root=root),(False,"evergreen_unverified_timestamp"))
                    self.assertEqual(allowed(now,root=root,kind="official_breaking"),(True,"verified_official_breaking"))
            row={"source":"Guide GTA VI Italia","status":"rejected"}
            path.write_text(json.dumps({"entries":{"older":row}}))
            self.assertTrue(evergreen_allowed(now,root=root)[0])
            row={"source":"VGC","status":"sent","reserved_utc":now.isoformat()}
            path.write_text(json.dumps({"entries":{"news":row}}))
            self.assertTrue(evergreen_allowed(now,root=root)[0])
            path.write_text("{invalid")
            self.assertEqual(evergreen_allowed(now,root=root),(False,"evergreen_unreadable_ledger"))


if __name__=="__main__":
    unittest.main()

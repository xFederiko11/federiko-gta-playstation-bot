"""Behavioral tests for source acquisition boundaries and non-publishing previews."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import video_guide_pipeline_v1 as v

NOW = datetime(2026, 11, 30, 10, tzinfo=timezone.utc)
REGISTRY = {"sources": [{"name": "GTA Series Videos", "tier": "specialist_video", "collection": "read_only_feed"}]}


def feed(ids=("abcdefghijk",)):
    return {"schema": "gta6-research-digest-v1", "generated_utc": NOW.isoformat(),
            "candidates": [{"tier": "specialist_video", "source": "GTA Series Videos",
                            "title": "GTA VI How to study animals guide",
                            "url": "https://www.youtube.com/watch?v=" + ident,
                            "published_utc": (NOW - timedelta(hours=2)).isoformat()} for ident in ids]}


def segments():
    return v.normalize_segments([
        {"start": 10, "duration": 8, "text": "Choose binoculars in the item wheel and look for an animal in the nearby area."},
        {"start": 24, "duration": 10, "text": "Keep the animal centered in the binocular view until the study interaction appears on the screen."},
        {"start": 40, "duration": 8, "text": "Use the study interaction and open the progress menu to check whether the species has been recorded."}])


def guide():
    return {"title": "GTA VI: come studiare gli animali",
            "intro": "Segui questi passaggi per usare il binocolo e controllare la specie nel menu dei progressi.",
            "requirements": "Serve il binocolo nella ruota degli oggetti.",
            "where": "Cerca un animale nella zona vicina.",
            "result": "Il menu dei progressi mostra la specie registrata.",
            "steps": [
                {"action": "Seleziona il binocolo nella ruota degli oggetti.", "check": "Puoi osservare la zona attraverso il binocolo.", "segments": [0]},
                {"action": "Mantieni l'animale al centro dell'inquadratura.", "check": "Aspetta che compaia il comando per studiarlo.", "segments": [1]},
                {"action": "Usa il comando per studiare l'animale.", "check": "Apri i progressi e controlla la specie registrata.", "segments": [2]}]}


class PipelineTests(unittest.TestCase):
    def test_sources_are_selected_from_existing_registry(self):
        rows = v.candidates(feed(), REGISTRY, NOW)
        self.assertEqual([r["video_id"] for r in rows], ["abcdefghijk"])

    def test_wrong_game_or_unregistered_creator_does_not_reach_acquisition(self):
        for change in ({"source": "Unknown"}, {"tier": "community"}, {"title": "GTA V walkthrough"},
                       {"title": "GTA VI and GTA Online guide"}, {"title": "GTA VI official trailer"}):
            data = feed()
            data["candidates"][0].update(change)
            self.assertEqual(v.candidates(data, REGISTRY, NOW), [], change)

    def test_denied_video_is_not_rerouted(self):
        self.assertEqual(v.candidates(feed(("mu_VCQKeXvM",)), REGISTRY, NOW), [])

    def test_stale_digest_is_not_used_as_fresh_research(self):
        with self.assertRaisesRegex(v.Hold, "stale_research"):
            v.candidates(feed(), REGISTRY, NOW + timedelta(days=2))

    def test_naive_publication_dates_are_rejected(self):
        data = feed()
        data["candidates"][0]["published_utc"] = "2026-11-30T08:00:00"
        self.assertEqual(v.candidates(data, REGISTRY, NOW), [])

    def test_duplicate_video_is_only_selected_once(self):
        self.assertEqual(len(v.candidates(feed(("abcdefghijk", "abcdefghijk")), REGISTRY, NOW)), 1)

    def test_canonical_video_urls_only(self):
        for url in ("http://www.youtube.com/watch?v=abcdefghijk", "https://www.youtube.com.evil/watch?v=abcdefghijk",
                    "https://user@www.youtube.com/watch?v=abcdefghijk", "https://www.youtube.com:443/watch?v=abcdefghijk",
                    "https://www.youtube.com/watch?v=abcdefghijk&next=https://evil.test", "https://www.youtube.com/watch?v=abcdefghijk#x"):
            with self.assertRaises(v.Hold, msg=url):
                v.video_id(url)

    def test_caption_data_is_bounded_and_never_silently_clipped(self):
        for altered in ([], [{"start": -1, "duration": 3, "text": "bad"}] * 3,
                        [{"start": float("nan"), "duration": 3, "text": "bad"}] * 3):
            with self.assertRaises(v.Hold):
                v.normalize_segments(altered)
        rows = segments()
        rows[0]["text"] = "x" * 2001
        with self.assertRaises(v.Hold):
            v.normalize_segments(rows)

    def test_real_caption_api_failure_stays_unavailable_without_fallback(self):
        api = Mock()
        api.YouTubeTranscriptApi.return_value.fetch.side_effect = RuntimeError("403 secret detail")
        with patch.dict("sys.modules", {"youtube_transcript_api": api}):
            with self.assertRaisesRegex(v.Hold, "^captions_unavailable$"):
                v.acquire(v.candidates(feed(), REGISTRY, NOW)[0])
        self.assertEqual(api.YouTubeTranscriptApi.return_value.fetch.call_count, 1)

    def test_caption_failure_advances_to_next_candidate(self):
        fetch = Mock(side_effect=[v.Hold("captions_unavailable"), (segments(), {"language": "en", "auto_captions": False})])
        writer = Mock(return_value=guide())
        result = v.run(feed(("abcdefghijk", "lmnopqrstuv")), REGISTRY, NOW, fetch, writer)
        self.assertIsNotNone(result["bundle"])
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(writer.call_count, 1)

    def test_exhausted_sources_never_load_model_or_create_guide(self):
        fetch = Mock(side_effect=v.Hold("captions_unavailable"))
        writer = Mock()
        result = v.run(feed(("abcdefghijk", "lmnopqrstuv", "12345678901")), REGISTRY, NOW, fetch, writer)
        self.assertIsNone(result["bundle"])
        self.assertEqual(fetch.call_count, 2)
        writer.assert_not_called()

    def test_failed_generation_does_not_spend_a_second_completion(self):
        fetch = Mock(return_value=(segments(), {}))
        writer = Mock(return_value={"insufficient_evidence": True})
        result = v.run(feed(("abcdefghijk", "lmnopqrstuv")), REGISTRY, NOW, fetch, writer)
        self.assertIsNone(result["bundle"])
        self.assertEqual(writer.call_count, 1)

    def test_missing_or_invented_evidence_is_rejected(self):
        for ids in ([9], [True], [0, 0], ["0"], [{}]):
            row = guide()
            row["steps"][0]["segments"] = ids
            with self.assertRaises(v.Hold):
                v.validate_guide(row, segments())

    def test_fabricated_prices_or_controls_are_rejected(self):
        for action in ("Premi R1 per aprire il binocolo.", "Compra il pass a 500 dollari."):
            row = guide()
            row["steps"][0]["action"] = action
            with self.assertRaisesRegex(v.Hold, "unsupported_number_or_control"):
                v.validate_guide(row, segments())

    def test_long_sentences_and_false_testing_claims_are_rejected(self):
        row = guide()
        row["intro"] = "parola " * 29
        with self.assertRaisesRegex(v.Hold, "sentences_too_long"):
            v.validate_guide(row, segments())
        row = guide()
        row["intro"] += " Abbiamo testato questa procedura."
        with self.assertRaisesRegex(v.Hold, "unsupported_verification_claim"):
            v.validate_guide(row, segments())

    def test_duplicate_actions_and_markup_are_rejected(self):
        row = guide()
        row["steps"][1]["action"] = row["steps"][0]["action"]
        with self.assertRaisesRegex(v.Hold, "duplicate_step"):
            v.validate_guide(row, segments())
        row = guide()
        row["title"] = "<script>bad payload</script>"
        with self.assertRaises(v.Hold):
            v.validate_guide(row, segments())

    def test_guide_preserves_real_timecodes_without_fake_media_or_publication(self):
        candidate = v.candidates(feed(), REGISTRY, NOW)[0]
        row = v.bundle(candidate, segments(), {"language": "en"}, guide(), "a" * 64)
        self.assertEqual([s["source_second"] for s in row["guide"]["steps"]], [10, 24, 40])
        self.assertEqual(row["publication"], {"site": "not_published", "x": "not_sent"})
        self.assertTrue(all(frame["status"] == "not_acquired" for frame in row["frames"]))
        self.assertFalse(row["evidence"]["playback_verified"])
        self.assertNotIn("Choose binoculars", json.dumps(row))
        self.assertIn("&t=24s", v.markdown(row))

    def test_model_truncation_is_not_accepted_as_a_complete_guide(self):
        engine = Mock()
        engine.tokenize.return_value = [1]
        engine.create_chat_completion.return_value = {"choices": [{"finish_reason": "length", "message": {"content": json.dumps(guide())}}]}
        writer = v.LocalWriter("not-used.gguf")
        writer.engine = engine
        with self.assertRaisesRegex(v.Hold, "incomplete_model_output"):
            writer(v.candidates(feed(), REGISTRY, NOW)[0], segments())

    def test_model_is_not_called_when_context_exceeds_budget(self):
        engine = Mock()
        engine.tokenize.return_value = [1] * 5501
        writer = v.LocalWriter("not-used.gguf")
        writer.engine = engine
        with self.assertRaisesRegex(v.Hold, "model_context_budget"):
            writer(v.candidates(feed(), REGISTRY, NOW)[0], segments())
        engine.create_chat_completion.assert_not_called()


if __name__ == "__main__":
    unittest.main()

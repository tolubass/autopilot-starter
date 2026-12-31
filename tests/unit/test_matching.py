"""Unit tests for the matching agent: filters, advert fact extraction and scoring."""
import unittest
from datetime import date

from autopilot.agents.matching import apply_filters, rank, score_job
from autopilot.agents.matching.advert_facts import extract
from autopilot.agents.matching.filters import age_days
from autopilot.agents.matching.scoring import contains_word
from autopilot.core.models import Job

PROFILE = {"target_titles": ["data analyst"], "skills": ["python", "sql"], "avoid_title_words": ["intern"], "preferred_locations": ["remote"]}


def job(title="Data Analyst", company="Co", loc="Remote", url="https://example.org/1", desc="python sql", posted=None, jid="1"):
    return Job("test", jid, title, company, loc, url, desc, posted)


class AdvertFactTests(unittest.TestCase):
    def test_years_degree_remote_and_deadline(self):
        f = extract("Requires 3+ years of experience (5 years preferred). Master's degree. Fully remote. Deadline: 15 January 2027.")
        self.assertEqual((f.years_required, f.degree, f.remote), (3, "master", True))
        self.assertEqual(f.deadline_text, "15 January 2027")
        self.assertEqual(f.evidence["years"], "3+ years")

    def test_highest_degree_wins_by_rule_order(self):
        self.assertEqual(extract("A PhD or a Master's degree").degree, "phd")
        self.assertEqual(extract("Bachelor's degree required").degree, "bachelor")

    def test_onsite_and_unknown(self):
        self.assertIs(extract("This is an on-site role").remote, False)
        f = extract("A nice job.")
        self.assertEqual((f.years_required, f.degree, f.remote, f.deadline_text), (None, None, None, None))

    def test_absurd_year_numbers_are_ignored(self):
        self.assertIsNone(extract("Founded 150 years ago").years_required)

    def test_empty_text(self):
        self.assertEqual(extract("").years_required, None)
        self.assertEqual(extract(None).degree, None)


class ScoringTests(unittest.TestCase):
    def test_contains_word_is_whole_word_and_case_insensitive(self):
        self.assertTrue(contains_word("We use PYTHON 3", "python"))
        self.assertFalse(contains_word("pythonic style", "python"))
        self.assertTrue(contains_word("c++ and sql", "c++"))

    def test_good_match_beats_poor_match(self):
        self.assertGreater(score_job(job(), PROFILE).score, score_job(job("Chef", desc="cooking", loc="Paris"), PROFILE).score)

    def test_perfect_match_scores_the_sum_of_weights_for_matched_parts(self):
        s = score_job(job(desc="python sql"), PROFILE)
        self.assertEqual(s.score, round(0.5 + 0.4 * (2 / 5) + 0.1, 3))
        self.assertEqual(len(s.reasons), 3)

    def test_avoid_word_scores_zero(self):
        s = score_job(job("Data Analyst Intern"), PROFILE)
        self.assertEqual((s.score, s.reasons), (0.0, ["title contains a word you want to avoid"]))

    def test_skill_match_is_whole_word(self):
        reasons = score_job(job("Engineer", desc="knows pythonic style"), {"skills": ["python"]}).reasons
        self.assertFalse(any("skills" in r for r in reasons))

    def test_no_location_preference_gives_the_location_credit_without_a_reason(self):
        s = score_job(job(), {"target_titles": ["data analyst"]})
        self.assertEqual(s.score, 0.6)
        self.assertFalse(any("location" in r for r in s.reasons))

    def test_experience_penalty_only_applies_above_the_limit(self):
        prof = dict(PROFILE, max_years_required=3)
        base = score_job(job(desc="python sql 2 years of experience"), prof)
        over = score_job(job(desc="python sql 8 years of experience"), prof)
        self.assertEqual(round(base.score - over.score, 3), 0.2)
        self.assertTrue(any("asks for 8 years" in r for r in over.reasons))

    def test_penalty_never_goes_below_zero(self):
        s = score_job(job("Chef", desc="8 years", loc="Paris"), dict(PROFILE, max_years_required=1))
        self.assertGreaterEqual(s.score, 0.0)

    def test_rank_filters_sorts_and_keeps_order_for_ties(self):
        ranked = rank([job("Chef"), job("Data Analyst", desc="python"), job("Data Analyst", desc="python sql", url="u2", jid="2")], PROFILE)
        self.assertEqual([r.job.job_id for r in ranked], ["2", "1"])

    def test_rank_threshold_is_adjustable(self):
        self.assertEqual(len(rank([job("Chef", loc="Paris", desc="x")], PROFILE, minimum=0.0)), 1)
        self.assertEqual(rank([job("Chef", loc="Paris", desc="x")], PROFILE), [])


class FilterTests(unittest.TestCase):
    def test_duplicates_by_link_and_by_title_and_company(self):
        kept, dropped = apply_filters([job(), job(), job(url="https://example.org/2", jid="2")], {})
        self.assertEqual((len(kept), dropped["duplicate"]), (1, 2))

    def test_each_filter_and_its_count(self):
        prof = {"exclude_words": ["clearance"], "require_location_words": ["remote", "berlin"], "exclude_companies": ["Bad Co"], "max_age_days": 30}
        jobs = [job(desc="needs clearance", url="u1", jid="1"), job(loc="Paris", url="u2", jid="2", title="B"), job(company="Bad Co", url="u3", jid="3", title="C"),
                job(posted="2025-01-01", url="u4", jid="4", title="D"), job(title="Good", url="u5", jid="5", posted="2026-12-25")]
        kept, dropped = apply_filters(jobs, prof, today=date(2026, 12, 31))
        self.assertEqual([j.title for j in kept], ["Good"])
        self.assertEqual({k: v for k, v in dropped.items() if v}, {"excluded word": 1, "location": 1, "company": 1, "too old": 1})

    def test_jobs_without_a_date_are_not_dropped_as_too_old(self):
        kept, _ = apply_filters([job(posted=None)], {"max_age_days": 1}, today=date(2026, 12, 31))
        self.assertEqual(len(kept), 1)

    def test_empty_profile_keeps_everything_unique(self):
        kept, dropped = apply_filters([job(url="a", jid="1", title="A"), job(url="b", jid="2", title="B")], {})
        self.assertEqual((len(kept), sum(dropped.values())), (2, 0))

    def test_age_days(self):
        today = date(2026, 12, 31)
        self.assertEqual(age_days("2026-12-21T10:00:00Z", today), 10)
        self.assertEqual(age_days("2026-12-21", today), 10)
        self.assertIsNone(age_days("yesterday", today))
        self.assertIsNone(age_days(None, today))


if __name__ == "__main__":
    unittest.main()


class TitleFilterTests(unittest.TestCase):
    def test_title_matches_needs_every_word_of_one_phrase(self):
        from autopilot.agents.matching.filters import title_matches
        self.assertTrue(title_matches("Senior Data Analyst (Remote)", ["data analyst"]))
        self.assertTrue(title_matches("Analyst, Data", ["data analyst"]))
        self.assertFalse(title_matches("Data Engineer", ["data analyst"]))
        self.assertFalse(title_matches("Database Analyst", ["data analyst"]))      # whole words only
        self.assertTrue(title_matches("Statistician", ["data analyst", "statistician"]))
        self.assertTrue(title_matches("C++ Developer", ["c++ developer"]))
        self.assertFalse(title_matches("Anything", [""]))

    def test_filter_counts_not_relevant(self):
        jobs = [job(title="Data Analyst", url="a", jid="1"), job(title="Chef", url="b", jid="2")]
        kept, dropped = apply_filters(jobs, {"require_title_phrases": ["data analyst"]})
        self.assertEqual(([j.title for j in kept], dropped["not relevant"]), (["Data Analyst"], 1))

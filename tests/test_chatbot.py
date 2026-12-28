"""Checks the chatbot's answers to common visitor questions against the real resume PDF.

Run from the project root:  python -m unittest discover tests
Runs without an API key (extractive answers); an ANTHROPIC_API_KEY in the environment is ignored.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.pop("ANTHROPIC_API_KEY", None)

from chatbot import ResumeChatbot, is_current  # noqa: E402

BOT = ResumeChatbot()


def ask(question, history=None):
    return BOT.answer(question, history)


class ResumeParsing(unittest.TestCase):
    def test_roles_parsed_most_recent_first(self):
        titles = [r["title"] for r in BOT.index.roles]
        self.assertEqual(titles[0], "Senior AI Engineer")
        self.assertEqual(titles[-1], "HR Associate")
        self.assertEqual(len(titles), 5)

    def test_current_role_is_open_ended(self):
        self.assertTrue(is_current(BOT.index.roles[0]["dates"]))
        self.assertFalse(is_current(BOT.index.roles[1]["dates"]))

    def test_every_role_has_bullets(self):
        for role in BOT.index.roles:
            self.assertTrue(BOT.index.role_bullets(role), role)

    def test_contact(self):
        c = BOT.index.contact
        self.assertEqual(c["email"], "abhimithrapeddi07@gmail.com")
        self.assertEqual(c["location"], "Hyderabad, India")


class Answers(unittest.TestCase):
    def test_overview_names_current_and_previous_roles(self):
        r = ask("Tell me about Abhi")
        self.assertEqual(r["mode"], "about")
        self.assertIn("currently works as Senior AI Engineer at Asakta", r["answer"])
        self.assertIn("Before that, as Machine Learning Engineer at vSplash", r["answer"])
        self.assertNotIn("{", r["answer"])

    def test_current_role(self):
        for q in ("What is the current role?", "Where does he work?", "who does he work for"):
            r = ask(q)
            self.assertEqual(r["mode"], "direct", q)
            self.assertTrue(r["answer"].startswith("His current role is Senior AI Engineer at Asakta"), q)

    def test_before_that_steps_back_one_role(self):
        history = [{"role": "user", "content": "current role?"},
                   {"role": "assistant", "content": "His current role is Senior AI Engineer at Asakta."}]
        self.assertIn("Machine Learning Engineer at vSplash", ask("and before that?", history)["answer"])

    def test_work_history_lists_all_roles(self):
        answer = ask("work history")["answer"]
        for org in ("Asakta", "vSplash", "Young Minds", "Innomatics", "Tenpath"):
            self.assertIn(org, answer)

    def test_first_job(self):
        self.assertIn("HR Associate", ask("What was his first job?")["answer"])

    def test_specific_skill_question_is_not_the_overview(self):
        r = ask("is he good at python")
        self.assertNotEqual(r["mode"], "about")
        self.assertIn("Python", r["answer"])

    def test_role_specific_question_searches_that_role(self):
        r = ask("what does he do at vsplash")
        self.assertNotEqual(r["mode"], "about")
        self.assertIn("vSplash", r["answer"])

    def test_broad_questions_get_the_overview(self):
        for q in ("What is he good at?", "Why should we hire him?", "what does he do?"):
            self.assertEqual(ask(q)["mode"], "about", q)

    def test_new_role_is_searchable(self):
        self.assertIn("Asakta", ask("what did he do at asakta")["answer"])

    def test_contact_and_location(self):
        self.assertIn("abhimithrapeddi07@gmail.com", ask("How can I contact him?")["answer"])
        self.assertIn("Hyderabad", ask("Where is he based?")["answer"])

    def test_not_on_resume(self):
        self.assertEqual(ask("What is his notice period?")["mode"], "not_on_resume")

    def test_years(self):
        self.assertIn("7+ years", ask("How many years of experience does he have?")["answer"])

    def test_projects_list(self):
        answer = ask("What projects has he built?")["answer"]
        self.assertIn("8 key projects", answer)

    def test_arise(self):
        self.assertIn("voice summons", ask("Arise")["answer"])


if __name__ == "__main__":
    unittest.main()

import os
import tempfile
import time
import unittest

from backend import db


class TestDb(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["EVERGREEN_DB"] = os.path.join(self.tmp.name, "test.db")
        db.init_db()

    def tearDown(self):
        os.environ.pop("EVERGREEN_DB", None)
        self.tmp.cleanup()

    def test_create_and_get_conversation(self):
        cid = db.create_conversation("Physics help")
        conv = db.get_conversation(cid)
        self.assertEqual(conv["title"], "Physics help")
        self.assertIsNone(db.get_conversation(9999))

    def test_default_title(self):
        cid = db.create_conversation()
        self.assertEqual(db.get_conversation(cid)["title"], "New chat")

    def test_messages_keep_order_and_model(self):
        cid = db.create_conversation()
        db.add_message(cid, "user", "hello")
        db.add_message(cid, "assistant", "hi there", model_used="gemini")
        msgs = db.get_messages(cid)
        self.assertEqual([m["role"] for m in msgs], ["user", "assistant"])
        self.assertEqual(msgs[0]["content"], "hello")
        self.assertIsNone(msgs[0]["model_used"])
        self.assertEqual(msgs[1]["model_used"], "gemini")

    def test_invalid_role_rejected(self):
        cid = db.create_conversation()
        with self.assertRaises(ValueError):
            db.add_message(cid, "robot", "beep")

    def test_message_to_missing_conversation_rejected(self):
        with self.assertRaises(ValueError):
            db.add_message(12345, "user", "anyone there?")

    def test_rename(self):
        cid = db.create_conversation("old")
        self.assertTrue(db.rename_conversation(cid, "new"))
        self.assertEqual(db.get_conversation(cid)["title"], "new")
        self.assertFalse(db.rename_conversation(9999, "x"))

    def test_delete_removes_messages_too(self):
        cid = db.create_conversation()
        db.add_message(cid, "user", "bye")
        self.assertTrue(db.delete_conversation(cid))
        self.assertIsNone(db.get_conversation(cid))
        self.assertEqual(db.get_messages(cid), [])
        self.assertFalse(db.delete_conversation(cid))

    def test_recent_activity_moves_chat_to_top(self):
        first = db.create_conversation("first")
        time.sleep(0.02)
        second = db.create_conversation("second")
        self.assertEqual(db.list_conversations()[0]["id"], second)
        time.sleep(0.02)
        db.add_message(first, "user", "bump")
        self.assertEqual(db.list_conversations()[0]["id"], first)

    def test_data_persists_across_connections(self):
        cid = db.create_conversation("persist")
        db.add_message(cid, "user", "still here?")
        self.assertEqual(len(db.get_messages(cid)), 1)
        self.assertEqual(len(db.list_conversations()), 1)

    def test_unicode_content(self):
        cid = db.create_conversation("ಕನ್ನಡ")
        db.add_message(cid, "user", "नमस्ते 👋")
        self.assertEqual(db.get_messages(cid)[0]["content"], "नमस्ते 👋")


if __name__ == "__main__":
    unittest.main()

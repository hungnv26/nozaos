"""Tests for nozaos_ai.keys.

The real password store (KDE Wallet) is never opened here. A test either
uses the NOZAOS_AI_KEY override, or puts a small pretend store in the place
of the `secretstorage` module for as long as it runs.
"""

import os
import threading
import sys
import types
import unittest
from unittest import mock

import support
from nozaos_ai import keys


class PretendStore:
    """As much of the `secretstorage` module as keys.py uses, kept in memory."""

    class Item:
        def __init__(self, collection, label, attributes, secret):
            self.collection, self.label, self.attributes, self.secret = collection, label, attributes, secret

        def get_secret(self):
            return self.secret

        def delete(self):
            self.collection.items.remove(self)

    class Collection:
        def __init__(self, locked):
            self.items = []
            self.locked = locked
            self.times_unlocked = 0

        def is_locked(self):
            return self.locked

        def unlock(self):
            self.locked = False
            self.times_unlocked += 1

        def search_items(self, attributes):
            # A list, not a live view: keys.py deletes while it goes through it.
            return [item for item in self.items if item.attributes == attributes]

        def create_item(self, label, attributes, secret, replace=False):
            item = PretendStore.Item(self, label, dict(attributes), secret)
            self.items.append(item)
            return item

    class Connection:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    def __init__(self, locked=False):
        self.collection = self.Collection(locked)
        self.connections = []

    @property
    def times_opened(self):
        return len(self.connections)

    def module(self):
        module = types.ModuleType("secretstorage")

        def dbus_init():
            self.connections.append(self.Connection())
            return self.connections[-1]

        module.dbus_init = dbus_init
        module.get_default_collection = lambda bus: self.collection
        return module


class KeysTestCase(support.CoreTestCase):
    def use_store(self, store):
        """Puts a pretend store (or None: no store at all) where keys.py imports from."""
        replaced = mock.patch.dict(sys.modules, {"secretstorage": store.module() if store else None})
        replaced.start()
        self.addCleanup(replaced.stop)
        return store


class OverrideTest(KeysTestCase):
    def test_the_override_is_the_key(self):
        store = self.use_store(PretendStore())
        os.environ["NOZAOS_AI_KEY"] = "key-from-the-environment"
        self.assertEqual(keys.get(), "key-from-the-environment")
        self.assertTrue(keys.has_key())
        self.assertEqual(store.times_opened, 0)

    def test_an_empty_override_means_no_key(self):
        # This is what every other test in tests/ai relies on.
        store = self.use_store(PretendStore())
        store.collection.create_item(keys.LABEL, keys.ATTRIBUTES, b"key-in-the-store")
        os.environ["NOZAOS_AI_KEY"] = ""
        self.assertEqual(keys.get(), "")
        self.assertFalse(keys.has_key())
        self.assertEqual(store.times_opened, 0)


class StoreTest(KeysTestCase):
    def setUp(self):
        super().setUp()
        # Without the override, keys.py goes to the store: the pretend one.
        del os.environ["NOZAOS_AI_KEY"]

    def test_no_key_at_first(self):
        self.use_store(PretendStore())
        self.assertEqual(keys.get(), "")
        self.assertFalse(keys.has_key())

    def test_a_key_that_was_set_can_be_read(self):
        store = self.use_store(PretendStore())
        keys.set("sk-test-123")
        self.assertEqual(keys.get(), "sk-test-123")
        self.assertTrue(keys.has_key())
        (item,) = store.collection.items
        self.assertEqual(item.secret, b"sk-test-123")
        self.assertEqual(item.attributes, keys.ATTRIBUTES)
        self.assertEqual(item.label, keys.LABEL)

    def test_a_new_key_replaces_the_old_one(self):
        store = self.use_store(PretendStore())
        keys.set("first")
        keys.set("second")
        self.assertEqual(keys.get(), "second")
        self.assertEqual(len(store.collection.items), 1)

    def test_an_empty_key_removes_it(self):
        store = self.use_store(PretendStore())
        keys.set("sk-test-123")
        keys.set("")
        self.assertEqual(keys.get(), "")
        self.assertFalse(keys.has_key())
        self.assertEqual(store.collection.items, [])

    def test_other_programs_secrets_are_left_alone(self):
        store = self.use_store(PretendStore())
        store.collection.create_item("A browser's password", {"application": "browser"}, b"hunter2")
        keys.set("sk-test-123")
        keys.set("")
        self.assertEqual([item.secret for item in store.collection.items], [b"hunter2"])
        self.assertEqual(keys.get(), "")

    def test_a_locked_store_is_unlocked_first(self):
        store = self.use_store(PretendStore(locked=True))
        keys.set("sk-test-123")
        self.assertEqual(store.collection.times_unlocked, 1)
        self.assertEqual(keys.get(), "sk-test-123")

    def test_every_connection_to_the_store_is_closed_again(self):
        # The service lives for the whole session; a connection left open at
        # every look at the key would add up.
        store = self.use_store(PretendStore())
        keys.set("sk-test-123")
        keys.get()
        keys.has_key()
        keys.set("")
        store.collection.create_item = None  # the next set() fails part of the way
        with self.assertRaises(keys.KeyStoreError):
            keys.set("again")
        self.assertEqual(store.times_opened, 5)
        self.assertTrue(all(connection.closed for connection in store.connections))

    def test_a_key_that_is_not_text_does_not_break_reading(self):
        store = self.use_store(PretendStore())
        store.collection.create_item(keys.LABEL, keys.ATTRIBUTES, b"\xff\xfekey")
        self.assertIsInstance(keys.get(), str)

    def test_without_a_store_there_is_no_key_and_saving_says_why(self):
        self.use_store(None)  # importing secretstorage now fails
        self.assertEqual(keys.get(), "")
        self.assertFalse(keys.has_key())
        with self.assertRaises(keys.KeyStoreError) as raised:
            keys.set("sk-test-123")
        self.assertIn("could not be opened", str(raised.exception))

    def test_a_store_that_refuses_says_so(self):
        store = self.use_store(PretendStore())

        def refuse(*arguments, **options):
            raise RuntimeError("the wallet said no")

        store.collection.create_item = refuse
        with self.assertRaises(keys.KeyStoreError) as raised:
            keys.set("sk-test-123")
        self.assertIn("refused", str(raised.exception))
        # The reason is not lost to whoever reads the log.
        self.assertIsInstance(raised.exception.__cause__, RuntimeError)


if __name__ == "__main__":
    unittest.main()


class WaitingStoreTest(KeysTestCase):
    """The store can put a window on the screen and answer only when the
    person does. On an installed system the first sign-in could not set the
    wallet up, the window came, and the whole service waited behind it."""

    def setUp(self):
        super().setUp()
        del os.environ["NOZAOS_AI_KEY"]
        self.addCleanup(setattr, keys, "_waiting", None)
        limit = mock.patch.object(keys, "WAIT", 0.3)
        limit.start()
        self.addCleanup(limit.stop)
        self.answered = threading.Event()
        self.addCleanup(self.answered.set)
        self.reads = 0

        def slow_read():
            self.reads += 1
            self.answered.wait(10)
            return "key-after-the-window"

        read = mock.patch.object(keys, "_read", slow_read)
        read.start()
        self.addCleanup(read.stop)

    def test_a_store_that_does_not_answer_means_no_key_for_now(self):
        self.assertEqual(keys.get(), "")
        self.assertFalse(keys.has_key())

    def test_one_read_waits_however_often_the_key_is_asked_for(self):
        for _ in range(5):
            keys.get()
        self.assertEqual(self.reads, 1)

    def test_the_answer_is_used_once_the_person_has_answered(self):
        self.assertEqual(keys.get(), "")
        self.answered.set()
        keys._waiting.join(5)
        self.assertEqual(keys.get(), "key-after-the-window")
        self.assertIsNone(keys._waiting)

    def test_saving_a_key_drops_the_read_that_was_waiting(self):
        self.use_store(PretendStore())
        self.assertEqual(keys.get(), "")
        keys.set("sk-new")
        self.assertIsNone(keys._waiting)

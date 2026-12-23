"""The API key, kept in the desktop's password store (KDE Wallet).

It is reached through the Secret Service interface, the same one browsers
and mail programs use, so the key is stored encrypted and never in a file
of NozaOS's own. NOZAOS_AI_KEY in the environment overrides it, for tests.
"""

import contextlib
import os
import threading

from .i18n import _

ATTRIBUTES = {"application": "nozaos-ai", "kind": "api-key"}
# What the password store shows as the name of the entry.
LABEL = _("NozaOS Assistant: key for the AI service")


# How long a read waits for the password store. The store can put a window
# on the screen (a new wallet, a wallet's password) and answers only when
# the person does: without a limit, Settings > AI and the assistant waited
# with it and looked as if they were not running.
WAIT = 8
_guard = threading.Lock()
_waiting = None  # the read that is still waiting for the store's answer


class KeyStoreError(Exception):
    """The password store could not be used. The message is for the user."""


@contextlib.contextmanager
def _collection():
    """The password store's default collection, on a connection of its own
    that is closed again afterwards."""
    try:
        import secretstorage
        bus = secretstorage.dbus_init()
    except Exception as error:  # every failure here means "no usable store"
        raise KeyStoreError(
            _("The password store (KDE Wallet) could not be opened, so the key was not saved.")
        ) from error
    try:
        try:
            collection = secretstorage.get_default_collection(bus)
            if collection.is_locked():
                collection.unlock()
        except Exception as error:
            raise KeyStoreError(
                _("The password store (KDE Wallet) could not be opened, so the key was not saved.")
            ) from error
        yield collection
    finally:
        bus.close()


def _read():
    try:
        with _collection() as collection:
            for item in collection.search_items(ATTRIBUTES):
                return item.get_secret().decode("utf-8", "replace")
    except Exception:  # no store, a locked store or no key all mean "no key"
        return ""
    return ""


def get():
    """The key, or "" when there is none or the store has not answered within
    WAIT seconds. A read that is still waiting is kept: its answer is used by
    the first call after the person has answered the store's window."""
    global _waiting
    override = os.environ.get("NOZAOS_AI_KEY")
    if override is not None:
        return override
    with _guard:
        read, first_wait = _waiting, False
        if read is None:
            answer = []
            read = threading.Thread(target=lambda: answer.append(_read()), daemon=True)
            read.answer = answer
            read.start()
            _waiting, first_wait = read, True
    # Only the call that started the read waits for it; the others are told
    # "no key yet" at once.
    read.join(WAIT if first_wait else 0.2)
    if read.is_alive():
        return ""
    with _guard:
        if _waiting is read:
            _waiting = None
    return read.answer[0] if read.answer else ""


def has_key():
    return bool(get())


def set(key):
    """Stores the key; an empty key removes it."""
    global _waiting
    with _guard:
        _waiting = None  # an older read's answer is out of date after this
    try:
        with _collection() as collection:
            for item in collection.search_items(ATTRIBUTES):
                item.delete()
            if key:
                collection.create_item(LABEL, ATTRIBUTES, key.encode("utf-8"), replace=True)
    except KeyStoreError:
        raise
    except Exception as error:
        raise KeyStoreError(_("The password store refused to save the key.")) from error

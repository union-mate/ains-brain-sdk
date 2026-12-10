"""Offline reference: a save-everything memory. Keeps every statement as said and returns all of them, at every time.
It never ends or hides anything, so it should fail every "mistake" case. Used by selftest.py; no network."""
import itertools

from .base import MemoryService


class Adapter(MemoryService):
    def __init__(self):
        self.users, self._ids = {}, itertools.count(1)

    def new_user(self):
        user = f"naive-{next(self._ids)}"
        self.users[user] = []
        return user

    def store(self, user, text, said_at):
        self.users[user].append(text)

    def ask(self, user, question, as_of=None):
        return list(self.users[user])

    def delete_user(self, user):
        self.users.pop(user, None)

import collections

from juntagrico.config import Config


class Vocabulary(collections.UserDict):
    def __getitem__(self, name):
        if name not in self.data:
            value = Config.vocabulary(name)
            if value is None:
                raise LookupError(f"Vocabulary entry '{name}' not found")
            self.data[name] = value
        return self.data[name]


def vocabulary(request):
    return {"vocabulary": Vocabulary()}

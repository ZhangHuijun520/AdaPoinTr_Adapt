def read_text(self, filename):
    with suppress(
        FileNotFoundError,
        IsADirectoryError,
        KeyError,
        NotADirectoryError,
        PermissionError,
    ):
        return self._path.joinpath(filename).read_text(encoding='utf-8')

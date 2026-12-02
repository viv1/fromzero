# Community guides

Guides people wrote with fromzero and shared with everyone. They show up in the book under **Community**, and
`git pull` brings new ones and updates.

Each guide here:

- was written with `/fromzero-guide`, so every command output on its pages comes from a real run saved in its
  `captures/`, and every number is accounted for in `evidence.md`;
- passed `./fz lint` and the reviewer at every batch;
- says who wrote it and what it was tested with, and when, in `guide.toml`;
- is under [CC BY 4.0](../LICENSE-content): share and adapt it, crediting the author.

A pull request that adds or changes a guide must pass `./fz lint` in the repository's checks; a guide already here
that stops passing after a kit change gets a warning, for its author to fix, and doesn't block anyone else.

Software moves on, so mind the "tested with" date. Something wrong in one? Flag it in the book: **Fix now** fixes your
copy, and **Report upstream** opens an issue here.

To share a guide of yours: see "Share a guide you wrote" in [CONTRIBUTING.md](../CONTRIBUTING.md).

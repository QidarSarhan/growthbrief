# Contributing

From the product root, use the standard library and the synthetic fixture.
Use `py -3 -I` instead of `python3 -I` on Windows.

```sh
python3 -I tools/build.py
python3 -I -W error -m unittest discover -s tests
python3 -I tools/build.py --check
python3 -I tools/build.py --dist --expect-tag v0.1.0
```

Edit `docs/README.md.in` and `docs/README.ar.md.in` and run the first command
to regenerate both READMEs. The check verifies them and compares the expected synthetic excerpt against the fixture-driven
renderer and checks the release inputs. Keep the excerpt aligned with reviewed
output changes. The distribution command requires a fresh destination at
`dist/` and creates `dist/growthbrief-skill.zip`. Use a clean checkout for a
second release build. Use a synthetic brief to check installation and invocation in each host you intend to support.

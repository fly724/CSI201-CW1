# Test Guide

Run the suite from the `Codes` directory using Python 3.12 in the examiner-provided environment:

```bash
python3 -B -W always::ResourceWarning -m unittest discover -s tests -p 'test_*.py' -v
```

The suite uses only the Python standard library. Both `questions.json` and `questions_50.json`, the fixture in `fixtures/`, and `stub_server.py` are required by the tests. The stub is a test peer; the paired system uses `server.py`.

| Area | Coverage |
| --- | --- |
| Question bank | Required fields and types, identifier uniqueness, boundaries, file size, invalid UTF-8/JSON and extra fields |
| Protocol and client | Framing, message validation, commands and display |
| Rooms and gameplay | Membership, readiness, question order, deadlines, answers, scores and rankings |
| Integration | Actual server and client processes, replacement bank, startup validation, malformed input and disconnects |
| Concurrency | Ten clients in two rooms, isolation, slow peers, timing and shutdown |

A successful test run does not establish long-duration load, WAN performance or a global memory bound. Record the environment, command, expected and actual results, and defects for assessed verification. Run the full suite again after changes; historical results do not establish the state of a later revision.

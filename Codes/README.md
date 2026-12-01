# Networked Quiz Tournament: Operation Guide

A command-line quiz tournament using Python 3.12, the Python standard library, and TCP sockets. The server validates and reads the question bank, manages sessions and rooms, controls question timing, and calculates scores. Clients obtain quiz information from the server.

## Requirements and environment

- Use Python 3.12 and its standard library in the examiner-provided Docker environment. No third-party packages or installation step are required.
- Use a basic terminal for the server and for each client. The examples below assume all processes run in the same container and that their working directory is `Codes`.
- The server alone reads the question bank. Select an available port and a host address reachable by clients.

## Starting the server and clients

The required interfaces below run from the `Codes` directory inside the container:

```text
python3 server.py --host <server_IP> --port <port> --questions <json_path>
python3 client.py --server <server_IP> --port <port> --id <user_id> --name <display_name>
```

From `Codes`, start the server in one terminal:

```bash
python3 server.py --host 127.0.0.1 --port 5000 --questions questions.json
```

The server prints `SERVER_READY` after validating the entire question bank and opening the listening socket. An invalid bank produces a diagnostic and a non-zero exit without listening. Port `5000` is an example; select an available port.

From `Codes` in separate terminals, start two clients:

```bash
python3 client.py --server 127.0.0.1 --port 5000 --id user01 --name Alice
```

```bash
python3 client.py --server 127.0.0.1 --port 5000 --id user02 --name Bob
```

Both the user ID and display name must be unique among active users. These examples use loopback because the processes share a container; for another deployment, supply the server address reachable by the clients.

The `--questions` argument selects the server's bank. `questions.json` contains two quizzes with five questions each; `questions_50.json` contains five quizzes with ten questions each. A valid `questions.json` must still be included in the submission. Only the server reads the selected file; clients receive public quiz information and questions over the network.

## Client commands

| Command | Action |
| --- | --- |
| `/help` | Show the command list |
| `/quizzes` | List public quiz information |
| `/rooms` | List joinable rooms |
| `/create <quiz_id>` | Create a room and become its host |
| `/join <room_code>` | Join a room |
| `/players` | Show participants and readiness |
| `/ready` | Mark yourself ready |
| `/notready` | Cancel readiness in the lobby or after a game |
| `/start` | Start the quiz as host when the conditions are met |
| `/answer <A\|B\|C\|D>` | Answer the current question |
| `/score` | Show the leaderboard |
| `/leave` | Leave the room |
| `/status` | Show local identity, room and question status |
| `/quit` | Log out and close the client |

A single letter `A`, `B`, `C` or `D` can also be entered while a question is open.

### Example game

1. Alice runs `/quizzes`, then `/create network-basics` when using `questions.json`.
2. Bob runs `/rooms`, then `/join <room_code>` using the code returned to Alice.
3. Both players run `/ready`. Alice, as host, runs `/start`.
4. Each player answers each question, for example with `/answer B`. Questions close when all active players have answered or the time limit expires.
5. Review question results and the final leaderboard; use `/score`, `/leave` or `/quit` as needed.

The quiz IDs in `questions.json` are `network-basics` and `tcp-python`. When using another bank, run `/quizzes` to discover its IDs. A finished room can be replayed by its remaining players after they ready themselves again.

## Testing

From `Codes` inside the examiner environment, run:

```bash
python3 -B -W always::ResourceWarning -m unittest discover -s tests -p 'test_*.py' -v
```

The suite covers question-bank validation, protocol and client behavior, room and scoring rules, paired command-line operation, concurrency and failure handling. The recorded 2026-12-01 run before the duplicate-name change passed 108 tests; run the current suite in the examiner environment for the latest results. Test plans and coverage details are in [tests/README.md](tests/README.md).

## Assumptions and known limitations

- Active user IDs and display names must be unique. Matching is case-sensitive; exact duplicate names are rejected with `DUPLICATE_NAME` and can be reused after logout or disconnection. A reconnect starts a new session and does not restore the previous room or scores.
- A room holds at most 12 players. At least two players must be present and all must be ready before the host can start.
- Only lobby rooms are joinable. If the host leaves a lobby, the room closes. During or after a game, the earliest remaining player becomes host; departing players are removed from the room leaderboard.
- Questions follow the bank's order. The server uses a monotonic clock and closes a question early when all active players have answered. Correct answers are disclosed only after closure. Rankings are ordered by score, with equal scores sharing a rank.
- Room state, scores and session history are not persistent. There is no reconnect recovery or historical leaderboard.
- Each connection has a bounded 64-frame outgoing queue and a five-second write timeout. Long-running load, cross-host WAN behavior and a global memory limit have not been established by the recorded tests.
- Use `/quit` to log out a client and Ctrl+C in the server terminal to stop the server. Team verification, the final development report, contribution record and video demonstration remain required before submission.

## Source layout

- `server.py` and `client.py`: command-line entry points.
- `common/`: shared protocol framing and message validation.
- `quiz_server/`: question-bank validation, networking, sessions, rooms and game rules.
- `quiz_client/`: client input, networking and display.
- `tests/`: unit tests, integration tests and fixtures.

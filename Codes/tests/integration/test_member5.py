"""M5: real startup must validate before attempting to bind a socket."""
import asyncio
import copy
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest

CODES = Path(__file__).resolve().parents[2]


class StartupValidation(unittest.TestCase):
    def test_invalid_banks_fail_validation_before_binding_occupied_port(self):
        bank = json.loads((CODES / 'questions_50.json').read_text())
        invalid = copy.deepcopy(bank)
        invalid['quizzes'][-1]['questions'][-1]['points'] = True
        # Occupying the requested port distinguishes validation-first from bind-first.
        with socket.socket() as occupied, tempfile.TemporaryDirectory() as temp:
            occupied.bind(('127.0.0.1', 0))
            occupied.listen()
            port = occupied.getsockname()[1]
            path = Path(temp) / 'bank.json'
            cases = [None, b'', b'{', b'\xff', b'[]', b' ' * 1_000_001,
                     json.dumps(invalid).encode()]
            for data in cases:
                with self.subTest(case=None if data is None else data[:30]):
                    if data is not None:
                        path.write_bytes(data)
                    result = subprocess.run(
                        [sys.executable, 'server.py', '--host', '127.0.0.1',
                         '--port', str(port), '--questions', str(path)],
                        cwd=CODES, capture_output=True, timeout=5)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn(b'SERVER_READY', result.stdout)
                    self.assertIn(b'Server startup failed:', result.stderr)
                    self.assertNotIn(b'Address already in use', result.stderr)
                    self.assertNotIn(b'Traceback', result.stderr)
            # A valid bank reaches bind and therefore reports the occupied port.
            path.write_text(json.dumps(bank))
            result = subprocess.run(
                [sys.executable, 'server.py', '--host', '127.0.0.1',
                 '--port', str(port), '--questions', str(path)],
                cwd=CODES, capture_output=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'Address already in use', result.stderr)


class ReplacementBankCli(unittest.IsolatedAsyncioTestCase):
    async def test_submitted_client_reads_replacement_catalog_over_tcp(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            bank = json.loads((CODES / 'questions.json').read_text())
            template = bank['quizzes'][0]
            bank['quizzes'] = []
            for i in range(3):
                quiz = copy.deepcopy(template)
                quiz['quiz_id'] = f'replacement_{i}'
                quiz['title'] = f'Replacement Quiz {i}'
                for j, question in enumerate(quiz['questions']):
                    question['question_id'] = f'R_{i}_{j}'
                bank['quizzes'].append(quiz)
            bank_path = folder / 'replacement.json'
            bank_path.write_text(json.dumps(bank))
            with socket.socket() as reservation:
                reservation.bind(('127.0.0.1', 0))
                port = str(reservation.getsockname()[1])

            async def launch(script, *args, cwd=CODES):
                proc = await asyncio.create_subprocess_exec(
                    sys.executable, '-u', str(CODES / script), *args, cwd=cwd,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                async def cleanup():
                    if proc.returncode is None:
                        proc.kill()
                    await proc.communicate()
                self.addAsyncCleanup(cleanup)
                return proc

            async def expect(proc, marker):
                return await asyncio.wait_for(proc.stdout.readuntil(marker), 5)

            server = await launch('server.py', '--host', '127.0.0.1', '--port', port,
                                  '--questions', str(bank_path))
            await expect(server, b'SERVER_READY')
            # Client working directory contains no question-bank file.
            client_dir = folder / 'client'
            client_dir.mkdir()
            client = await launch('client.py', '--server', '127.0.0.1', '--port', port,
                                  '--id', 'replacement', '--name', 'Integration', cwd=client_dir)
            await expect(client, b'[LOGIN] connected as Integration')
            client.stdin.write(b'/quizzes\n')
            await client.stdin.drain()
            await expect(client, b'[QUIZZES] 3 available')
            await expect(client, b'replacement_2')
            client.stdin.write(b'/quit\n')
            await client.stdin.drain()
            await expect(client, b'[LOGOUT]')
            self.assertEqual(await asyncio.wait_for(client.wait(), 5), 0)


if __name__ == '__main__':
    unittest.main()

"""M5: compulsory schema, boundary and forward-compatibility checks."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from quiz_server.question_bank import load_and_validate_questions

CODES = Path(__file__).resolve().parents[2]


class QuestionBank(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'bank.json'
        self.bank = json.loads((CODES / 'questions.json').read_text())

    def load(self, bank):
        self.path.write_text(json.dumps(bank, ensure_ascii=False), encoding='utf-8')
        return load_and_validate_questions(self.path)

    def targets(self, bank):
        return [bank, bank['quizzes'][0], bank['quizzes'][0]['questions'][0]]

    def test_distributed_banks(self):
        for name in ('questions.json', 'questions_50.json'):
            with self.subTest(name=name):
                bank = load_and_validate_questions(CODES / name)
                self.assertGreaterEqual(len(bank['quizzes']), 2)

    def test_every_required_field_missing_or_wrong_type(self):
        fields = [('schema_version', 'quizzes'),
                  ('quiz_id', 'title', 'description', 'questions'),
                  ('question_id', 'text', 'options', 'answer', 'time_limit', 'points')]
        for level, names in enumerate(fields):
            for name in names:
                for bad in ('MISSING', None, [], {}, True, 1.5, 7, 'wrong'):
                    if bad == 'wrong' and name in ('quiz_id', 'title', 'description', 'question_id', 'text'):
                        continue
                    if type(bad) is int and name in ('schema_version', 'time_limit', 'points'):
                        continue
                    with self.subTest(level=level, field=name, bad=bad):
                        bank = copy.deepcopy(self.bank)
                        obj = self.targets(bank)[level]
                        if bad == 'MISSING':
                            del obj[name]
                        else:
                            obj[name] = bad
                        with self.assertRaises(ValueError):
                            self.load(bank)

    def test_string_and_integer_boundaries(self):
        cases = [(1, 'title', 1, 100), (1, 'description', 0, 300),
                 (2, 'text', 1, 500), (1, 'quiz_id', 1, 32),
                 (2, 'question_id', 1, 32), (2, 'time_limit', 5, 60),
                 (2, 'points', 1, 1000), (0, 'schema_version', 1, 1)]
        for level, name, low, high in cases:
            for n in (low - 1, low, high, high + 1):
                if n < 0:
                    continue
                with self.subTest(field=name, boundary=n):
                    bank = copy.deepcopy(self.bank)
                    value = n if name in ('time_limit', 'points', 'schema_version') else 'x' * n
                    self.targets(bank)[level][name] = value
                    if low <= n <= high:
                        self.load(bank)
                    else:
                        with self.assertRaises(ValueError):
                            self.load(bank)

    def test_array_bounds_and_global_identifiers(self):
        for count in (0, 1, 20, 21):
            bank = copy.deepcopy(self.bank)
            template = bank['quizzes'][0]
            bank['quizzes'] = []
            for i in range(count):
                quiz = copy.deepcopy(template)
                quiz['quiz_id'] = f'quiz_{i}'
                for j, q in enumerate(quiz['questions']):
                    q['question_id'] = f'q_{i}_{j}'
                bank['quizzes'].append(quiz)
            with self.subTest(quizzes=count):
                if 1 <= count <= 20:
                    self.load(bank)
                else:
                    with self.assertRaises(ValueError):
                        self.load(bank)
        for count in (0, 4, 5, 50, 51):
            bank = copy.deepcopy(self.bank)
            questions = bank['quizzes'][0]['questions']
            questions[:] = [dict(copy.deepcopy(questions[0]), question_id=f'unique_{i}') for i in range(count)]
            with self.subTest(questions=count):
                if 5 <= count <= 50:
                    self.load(bank)
                else:
                    with self.assertRaises(ValueError):
                        self.load(bank)
        for duplicate in ('quiz', 'same_quiz', 'other_quiz'):
            bank = copy.deepcopy(self.bank)
            a, b = bank['quizzes'][:2]
            if duplicate == 'quiz':
                b['quiz_id'] = a['quiz_id']
            elif duplicate == 'same_quiz':
                a['questions'][1]['question_id'] = a['questions'][0]['question_id']
            else:
                b['questions'][0]['question_id'] = a['questions'][0]['question_id']
            with self.subTest(duplicate=duplicate), self.assertRaises(ValueError):
                self.load(bank)

    def test_options_answers_and_visible_strings(self):
        for bad in ({}, dict(A='a', B='b', C='c'), dict(A='a', B='b', C='c', D='d', E='e'),
                    dict(A='', B='b', C='c', D='d'), dict(A='x'*201, B='b', C='c', D='d'),
                    dict(A=1, B='b', C='c', D='d')):
            bank = copy.deepcopy(self.bank)
            bank['quizzes'][0]['questions'][0]['options'] = bad
            with self.subTest(options=bad), self.assertRaises(ValueError):
                self.load(bank)
        for name, values in [('answer', ['', 'a', 'E', 1]), ('question_id', ['a b', '中文', 'a/b']),
                             ('text', ['', '   ', 'line\nbreak'])]:
            for value in values:
                bank = copy.deepcopy(self.bank)
                bank['quizzes'][0]['questions'][0][name] = value
                with self.subTest(field=name, value=value), self.assertRaises(ValueError):
                    self.load(bank)
        bank = copy.deepcopy(self.bank)
        bank['quizzes'][0]['questions'][0]['options']['A'] = 'x' * 200
        self.load(bank)

    def test_non_object_array_items_and_visible_metadata(self):
        for level, field in ((0, 'quizzes'), (1, 'questions')):
            for bad in (None, [], 'text', 1):
                bank = copy.deepcopy(self.bank)
                self.targets(bank)[level][field][0] = bad
                with self.subTest(field=field, value=bad), self.assertRaises(ValueError):
                    self.load(bank)
        for field in ('title', 'description'):
            for bad in ('   ', 'line\nbreak', '\x00'):
                bank = copy.deepcopy(self.bank)
                bank['quizzes'][0][field] = bad
                with self.subTest(field=field, value=bad), self.assertRaises(ValueError):
                    self.load(bank)

    def test_additional_fields_unicode_and_order_preserved(self):
        for obj in self.targets(self.bank):
            obj['future_extension'] = {'enabled': True}
        self.bank['quizzes'][0]['title'] = '网络知识'
        self.assertEqual(self.load(self.bank), self.bank)

    def test_file_errors_and_exact_byte_limit(self):
        with self.assertRaises(OSError):
            load_and_validate_questions(self.path)
        for data in (b'', b'{', b'\xff', b'[]', b'null', b'{"schema_version":NaN}', b' ' * 1_000_001):
            self.path.write_bytes(data)
            with self.subTest(data=data[:20]), self.assertRaises(ValueError):
                load_and_validate_questions(self.path)
        data = json.dumps(self.bank).encode()
        self.path.write_bytes(data + b' ' * (1_000_000 - len(data)))
        self.assertEqual(load_and_validate_questions(self.path), self.bank)
        with self.path.open('ab') as stream:
            stream.write(b' ')
        with self.assertRaises(ValueError):
            load_and_validate_questions(self.path)


if __name__ == '__main__':
    unittest.main()

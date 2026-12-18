"""Seed original Uzbek problems, executable sample tests, and a sample contest."""

import subprocess
import sys
import textwrap
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from problems.models import Contest, Problem, ProblemTag, TestCase


PROBLEM_DATA = [
    {
        'title': 'Ikki son yig‘indisi', 'difficulty': Problem.Difficulty.EASY,
        'tags': ['math', 'basics'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'Ikki butun son beriladi. Ularning yig‘indisini toping.',
        'input_format': 'Bitta qatorda a va b butun sonlari beriladi (-10^9 ≤ a, b ≤ 10^9).',
        'output_format': 'a + b qiymatini chiqaring.',
        'solution': 'a, b = map(int, input().split())\nprint(a + b)',
        'tests': ['2 3', '-7 4', '0 0', '1000000000 -1000000000', '-5 -8'],
    },
    {
        'title': 'Juftmi yoki toqmi', 'difficulty': Problem.Difficulty.EASY,
        'tags': ['math', 'basics'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'n butun soni beriladi. Uning juft yoki toq ekanini aniqlang.',
        'input_format': 'Bitta qatorda n butun soni beriladi (-10^18 ≤ n ≤ 10^18).',
        'output_format': 'Juft son uchun JUFT, aks holda TOQ so‘zini chiqaring.',
        'solution': 'n = int(input())\nprint("JUFT" if n % 2 == 0 else "TOQ")',
        'tests': ['8', '-3', '0', '1000000000000000000', '-999999999999999999'],
    },
    {
        'title': 'Massiv maksimumi', 'difficulty': Problem.Difficulty.EASY,
        'tags': ['arrays', 'basics'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'n ta butun sondan iborat massiv beriladi. Massivdagi eng katta qiymatni toping.',
        'input_format': 'Birinchi qatorda n (1 ≤ n ≤ 100000), keyingi qatorda n ta son beriladi.',
        'output_format': 'Massivning eng katta elementini chiqaring.',
        'solution': 'n = int(input())\na = list(map(int, input().split()))\nprint(max(a))',
        'tests': ['1\n9', '5\n1 8 3 2 4', '4\n-8 -2 -5 -9', '3\n7 7 7', '6\n-100 0 42 17 42 -3'],
    },
    {
        'title': 'Palindrom so‘z', 'difficulty': Problem.Difficulty.EASY,
        'tags': ['strings', 'basics'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'Faqat kichik lotin harflaridan iborat s so‘zi beriladi. So‘z chapdan va o‘ngdan bir xil o‘qilishini tekshiring.',
        'input_format': 'Bitta qatorda bo‘sh bo‘lmagan s so‘zi (1 ≤ |s| ≤ 100000).',
        'output_format': 'Palindrom bo‘lsa HA, aks holda YO‘Q chiqaring.',
        'solution': 's = input().strip()\nprint("HA" if s == s[::-1] else "YO‘Q")',
        'tests': ['alla', 'olma', 'a', 'ab', 'qovoq'],
    },
    {
        'title': 'Faktorial qiymati', 'difficulty': Problem.Difficulty.EASY,
        'tags': ['math', 'basics'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'n (0 ≤ n ≤ 100) beriladi. n! = 1·2·...·n qiymatini hisoblang; 0! = 1.',
        'input_format': 'Bitta qatorda n butun soni beriladi.',
        'output_format': 'n! qiymatini chiqaring.',
        'solution': 'import math\nn = int(input())\nprint(math.factorial(n))',
        'tests': ['0', '1', '5', '10', '20'],
    },
    {
        'title': 'Raqamlar yig‘indisi', 'difficulty': Problem.Difficulty.EASY,
        'tags': ['math', 'digits'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'Manfiy bo‘lmagan n sonining o‘nlik yozuvidagi raqamlar yig‘indisini toping.',
        'input_format': 'Bitta qatorda 0 ≤ n ≤ 10^18 sharti bajaruvchi n beriladi.',
        'output_format': 'n soni raqamlari yig‘indisini chiqaring.',
        'solution': 's = input().strip()\nprint(sum(map(int, s)))',
        'tests': ['0', '7', '12345', '1000000000000000000', '999999999999999999'],
    },
    {
        'title': 'Berilgan harfni sanash', 'difficulty': Problem.Difficulty.EASY,
        'tags': ['strings', 'counting'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'Kichik lotin harflaridan tuzilgan s satri va c harfi beriladi. c harfi satrda necha marta qatnashganini sanang.',
        'input_format': 'Birinchi qatorda s (1 ≤ |s| ≤ 100000), ikkinchi qatorda bitta kichik lotin harfi c beriladi.',
        'output_format': 's satrida c harfi uchrashlari sonini chiqaring.',
        'solution': 's = input().strip()\nc = input().strip()\nprint(s.count(c))',
        'tests': ['salom\no', 'banana\na', 'abc\nz', 'aaaa\na', 'b\nb'],
    },
    {
        'title': 'Eng kichik son', 'difficulty': Problem.Difficulty.EASY,
        'tags': ['arrays', 'basics'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'n ta butun sondan iborat ro‘yxat beriladi. Eng kichik elementni aniqlang.',
        'input_format': 'Birinchi qatorda n (1 ≤ n ≤ 100000), keyingi qatorda n ta butun son beriladi.',
        'output_format': 'Eng kichik elementni chiqaring.',
        'solution': 'n = int(input())\na = list(map(int, input().split()))\nprint(min(a))',
        'tests': ['1\n4', '5\n3 1 8 -2 6', '3\n-5 -1 -9', '4\n7 7 7 7', '6\n100 0 -100 50 20 -30'],
    },
    {
        'title': 'Berilgan oraliqdagi tub sonlar', 'difficulty': Problem.Difficulty.MEDIUM,
        'tags': ['math', 'primes'], 'time_limit': 1500, 'memory_limit': 128,
        'statement': 'n beriladi. 2 dan n gacha bo‘lgan barcha tub sonlarni o‘sish tartibida chiqaring.',
        'input_format': 'Bitta qatorda 0 ≤ n ≤ 200000 soni beriladi.',
        'output_format': 'Tub sonlarni bitta qatorda bo‘shliq bilan chiqaring. Tub son bo‘lmasa, bo‘sh qator chiqaring.',
        'solution': 'n = int(input())\nsieve = [True] * (n + 1)\nif n >= 0: sieve[0] = False\nif n >= 1: sieve[1] = False\nfor p in range(2, int(n ** 0.5) + 1):\n    if sieve[p]:\n        for k in range(p * p, n + 1, p): sieve[k] = False\nprint(" ".join(str(i) for i in range(2, n + 1) if sieve[i]))',
        'tests': ['1', '2', '10', '20', '0'],
    },
    {
        'title': 'Fibonacci hadi', 'difficulty': Problem.Difficulty.MEDIUM,
        'tags': ['math', 'dynamic-programming'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'Fibonacci ketma-ketligi F0=0, F1=1, Fn=F(n-1)+F(n-2) qoidasiga ega. Berilgan n uchun Fn ni toping.',
        'input_format': 'Bitta qatorda 0 ≤ n ≤ 500 soni beriladi.',
        'output_format': 'Fn qiymatini chiqaring.',
        'solution': 'n = int(input())\na, b = 0, 1\nfor _ in range(n): a, b = b, a + b\nprint(a)',
        'tests': ['0', '1', '2', '10', '50'],
    },
    {
        'title': 'Massivni tartiblash', 'difficulty': Problem.Difficulty.MEDIUM,
        'tags': ['arrays', 'sorting'], 'time_limit': 1500, 'memory_limit': 128,
        'statement': 'n ta butun son beriladi. Ularni kichikdan kattaga qarab tartiblang.',
        'input_format': 'Birinchi qatorda n (1 ≤ n ≤ 100000), keyingi qatorda n ta son beriladi.',
        'output_format': 'Tartiblangan sonlarni bitta qatorda bo‘shliq bilan chiqaring.',
        'solution': 'n = int(input())\na = list(map(int, input().split()))\nprint(*sorted(a))',
        'tests': ['1\n5', '5\n4 1 3 2 5', '4\n-1 8 0 -5', '5\n2 2 1 2 1', '3\n9 0 -9'],
    },
    {
        'title': 'Ikkilik qidiruv indeksi', 'difficulty': Problem.Difficulty.MEDIUM,
        'tags': ['arrays', 'search'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'O‘sish tartibida berilgan massiv va x soni beriladi. x ning eng chapdagi indeksini (0 dan boshlab) toping.',
        'input_format': 'Birinchi qatorda n va x (1 ≤ n ≤ 100000), ikkinchi qatorda n ta o‘sish tartibidagi butun son.',
        'output_format': 'x bo‘lsa uning eng chap indeksi, bo‘lmasa -1 chiqaring.',
        'solution': 'from bisect import bisect_left\nn, x = map(int, input().split())\na = list(map(int, input().split()))\ni = bisect_left(a, x)\nprint(i if i < n and a[i] == x else -1)',
        'tests': ['1 4\n4', '5 7\n1 3 7 7 9', '4 2\n1 3 5 8', '5 -2\n-5 -2 -2 0 4', '3 10\n1 2 3'],
    },
    {
        'title': 'Anagramma tekshiruvi', 'difficulty': Problem.Difficulty.MEDIUM,
        'tags': ['strings', 'sorting'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'Kichik lotin harflaridan tuzilgan ikkita satr beriladi. Harflarini qayta joylashtirib bir-biriga aylantirish mumkinligini aniqlang.',
        'input_format': 'Ikki qatorda s va t satrlari beriladi (1 ≤ uzunlik ≤ 100000).',
        'output_format': 'Anagramma bo‘lsa HA, aks holda YO‘Q chiqaring.',
        'solution': 'from collections import Counter\ns = input().strip()\nt = input().strip()\nprint("HA" if Counter(s) == Counter(t) else "YO‘Q")',
        'tests': ['listen\nsilent', 'olma\nbola', 'a\na', 'ab\na', 'aabb\nbbaa'],
    },
    {
        'title': 'Takrorlanmaydigan qiymatlar', 'difficulty': Problem.Difficulty.MEDIUM,
        'tags': ['arrays', 'hashing'], 'time_limit': 1500, 'memory_limit': 128,
        'statement': 'Sonlar ketma-ketligidan takrorlanganlarini olib tashlang. Birinchi uchragan tartibni saqlang.',
        'input_format': 'Birinchi qatorda n (0 ≤ n ≤ 100000), keyingi qatorda n ta butun son beriladi.',
        'output_format': 'Takrorlanmaydigan sonlarni dastlabki tartibida bo‘shliq bilan chiqaring. Natija bo‘sh bo‘lsa, bo‘sh qator chiqaring.',
        'solution': 'n = int(input())\na = list(map(int, input().split())) if n else []\nseen = set()\nout = []\nfor x in a:\n    if x not in seen: seen.add(x); out.append(x)\nprint(*out)',
        'tests': ['0\n', '1\n5', '6\n1 2 1 3 2 4', '5\n7 7 7 7 7', '5\n-1 0 -1 2 0'],
    },
    {
        'title': 'Prefiks yig‘indilari', 'difficulty': Problem.Difficulty.MEDIUM,
        'tags': ['arrays', 'prefix-sums'], 'time_limit': 1500, 'memory_limit': 128,
        'statement': 'Massiv beriladi. Har bir i uchun birinchi i element yig‘indisini chiqaring.',
        'input_format': 'Birinchi qatorda n (1 ≤ n ≤ 100000), keyingi qatorda n ta butun son beriladi.',
        'output_format': 'n ta prefiks yig‘indisini bitta qatorda chiqaring.',
        'solution': 'n = int(input())\na = list(map(int, input().split()))\ns = 0\nout = []\nfor x in a: s += x; out.append(s)\nprint(*out)',
        'tests': ['1\n5', '5\n1 2 3 4 5', '4\n-1 -2 5 0', '3\n0 0 0', '4\n1000000000 1000000000 -1000000000 2'],
    },
    {
        'title': 'GCD va LCM', 'difficulty': Problem.Difficulty.MEDIUM,
        'tags': ['math', 'number-theory'], 'time_limit': 1000, 'memory_limit': 64,
        'statement': 'Ikkita manfiy bo‘lmagan butun son a va b beriladi. Ularning eng katta umumiy bo‘luvchisi va eng kichik umumiy karralisini toping. LCM(0,0)=0 deb olinadi.',
        'input_format': 'Bitta qatorda 0 ≤ a,b ≤ 10^18 sonlari beriladi.',
        'output_format': 'GCD(a,b) va LCM(a,b) qiymatlarini bitta qatorda chiqaring.',
        'solution': 'import math\na, b = map(int, input().split())\ng = math.gcd(a, b)\nl = a * b // g if g else 0\nprint(g, l)',
        'tests': ['0 0', '8 12', '7 0', '13 13', '999999999999999999 3'],
    },
    {
        'title': 'Katakli yo‘lda eng katta qiymat', 'difficulty': Problem.Difficulty.HARD,
        'tags': ['arrays', 'dynamic-programming', 'dp'], 'time_limit': 2000, 'memory_limit': 128,
        'statement': 'n×m katakli jadval beriladi. Yuqori chap katakdan pastki o‘ng katakka faqat o‘ngga yoki pastga yurish mumkin. Yo‘ldagi sonlar yig‘indisining eng katta qiymatini toping.',
        'input_format': 'Birinchi qatorda n,m (1 ≤ n,m ≤ 500), keyingi n qatorda m tadan butun son beriladi.',
        'output_format': 'Mumkin bo‘lgan yo‘llar ichidagi eng katta yig‘indini chiqaring.',
        'solution': 'n, m = map(int, input().split())\ndp = [None] * m\nfor i in range(n):\n    row = list(map(int, input().split()))\n    for j, x in enumerate(row):\n        if i == 0 and j == 0: dp[j] = x\n        else:\n            top = dp[j]\n            left = dp[j - 1] if j else None\n            dp[j] = x + max(v for v in (top, left) if v is not None)\nprint(dp[-1])',
        'tests': ['1 1\n-5', '2 2\n1 2\n3 4', '2 3\n1 -1 2\n2 3 4', '3 1\n1\n-2\n5', '3 3\n0 0 0\n0 0 0\n0 0 0'],
    },
    {
        'title': 'Eng uzun umumiy ketma-ketlik', 'difficulty': Problem.Difficulty.HARD,
        'tags': ['strings', 'dynamic-programming', 'dp'], 'time_limit': 2000, 'memory_limit': 128,
        'statement': 'Ikki kichik lotin harfli satr beriladi. Har ikki satrda ham tartibi o‘zgarmagan holda qatnashadigan eng uzun ketma-ketlik uzunligini toping. Belgilar yonma-yon bo‘lishi shart emas.',
        'input_format': 'Ikki qatorda s va t beriladi (0 ≤ uzunlik ≤ 1000).',
        'output_format': 'Eng uzun umumiy ketma-ketlik uzunligini chiqaring.',
        'solution': 's = input().rstrip("\\n")\nt = input().rstrip("\\n")\nprev = [0] * (len(t) + 1)\nfor a in s:\n    cur = [0]\n    for j, b in enumerate(t, 1): cur.append(prev[j - 1] + 1 if a == b else max(prev[j], cur[-1]))\n    prev = cur\nprint(prev[-1])',
        'tests': ['a\na', 'abc\nxyz', 'abcde\nace', 'AGGTAB\nGXTXAYB', '\nabc'],
    },
    {
        'title': 'Labirintdagi eng qisqa yo‘l', 'difficulty': Problem.Difficulty.HARD,
        'tags': ['graphs', 'bfs', 'shortest-path'], 'time_limit': 2000, 'memory_limit': 128,
        'statement': 'N×M labirint beriladi: # — devor, . — ochiq katak, S — boshlanish, T — manzil. Har yurishda yuqori, past, chap yoki o‘ng qo‘shni katakka o‘tiladi. S dan T gacha eng kam yurish sonini toping.',
        'input_format': 'Birinchi qatorda N,M (1 ≤ N,M ≤ 500), keyingi N qatorda uzunligi M bo‘lgan labirint satrlari beriladi.',
        'output_format': 'Eng kam yurishlar sonini, yo‘l mavjud bo‘lmasa -1 chiqaring.',
        'solution': 'from collections import deque\nn, m = map(int, input().split())\ngrid = [input().strip() for _ in range(n)]\nfor i in range(n):\n    for j in range(m):\n        if grid[i][j] == "S": start = (i, j)\n        if grid[i][j] == "T": target = (i, j)\nd = [[-1] * m for _ in range(n)]\nd[start[0]][start[1]] = 0\nq = deque([start])\nwhile q:\n    i, j = q.popleft()\n    for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):\n        ni, nj = i + di, j + dj\n        if 0 <= ni < n and 0 <= nj < m and grid[ni][nj] != "#" and d[ni][nj] == -1:\n            d[ni][nj] = d[i][j] + 1\n            q.append((ni, nj))\nprint(d[target[0]][target[1]])',
        'tests': ['1 2\nST', '2 2\nS.\n.T', '1 3\nS#T', '2 1\nS\nT', '3 4\nS...\n##.#\n...T'],
    },
    {
        'title': 'Ryukzakning eng katta qiymati', 'difficulty': Problem.Difficulty.HARD,
        'tags': ['dynamic-programming', 'dp', 'knapsack'], 'time_limit': 2000, 'memory_limit': 128,
        'statement': 'Har bir buyumning og‘irligi va qiymati beriladi. Sig‘imi W bo‘lgan ryukzakka har buyumdan ko‘pi bilan bittadan joylab, umumiy og‘irlik W dan oshmagan holda qiymat yig‘indisini maksimum qiling.',
        'input_format': 'Birinchi qatorda n,W (0 ≤ n ≤ 100, 0 ≤ W ≤ 10000), keyingi n qatorda wi,vi (1 ≤ wi ≤ 10000, 0 ≤ vi ≤ 10^9) beriladi.',
        'output_format': 'Olish mumkin bo‘lgan eng katta qiymatni chiqaring.',
        'solution': 'n, capacity = map(int, input().split())\ndp = [0] * (capacity + 1)\nfor _ in range(n):\n    w, v = map(int, input().split())\n    for cap in range(capacity, w - 1, -1): dp[cap] = max(dp[cap], dp[cap - w] + v)\nprint(max(dp))',
        'tests': ['0 0', '1 5\n3 7', '3 5\n2 3\n3 4\n4 5', '2 2\n3 100\n4 200', '4 7\n1 1\n3 4\n4 5\n5 7'],
    },
]


def _problem_description(data):
    sample_lines = []
    for index, sample_input in enumerate(data['tests'][:2], start=1):
        sample_output = _run_reference_solution(data, sample_input)
        sample_lines.extend([
            f"Namuna {index} — kirish:", sample_input,
            f"Namuna {index} — chiqish:", sample_output if sample_output else '(bo‘sh qator)',
        ])
    return '\n\n'.join([
        data['statement'],
        f"Kirish formati:\n{data['input_format']}",
        f"Chiqish formati:\n{data['output_format']}",
        '\n'.join(sample_lines),
    ])


def _run_reference_solution(data, test_input):
    try:
        result = subprocess.run(
            [sys.executable, '-I', '-S', '-c', textwrap.dedent(data['solution'])],
            input=test_input,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CommandError(f"'{data['title']}' reference solution failed: {exc}") from exc
    if result.returncode != 0:
        raise CommandError(
            f"'{data['title']}' reference solution exited {result.returncode}: {result.stderr.strip()}"
        )
    return result.stdout.strip()


class Command(BaseCommand):
    help = 'Create 20 original Uzbek problems, generated test cases, and a sample contest.'

    @transaction.atomic
    def handle(self, *args, **options):
        if len(PROBLEM_DATA) != 20:
            raise CommandError(f'Expected 20 problem definitions, found {len(PROBLEM_DATA)}.')

        seeded_problems = []
        created_problems = 0
        created_test_cases = 0
        for index, data in enumerate(PROBLEM_DATA):
            if len(data['tests']) < 5:
                raise CommandError(f"'{data['title']}' must have at least five tests.")

            problem, created = Problem.objects.get_or_create(
                title=data['title'],
                defaults={
                    'description': _problem_description(data),
                    'time_limit': data['time_limit'],
                    'memory_limit': data['memory_limit'],
                    'difficulty': data['difficulty'],
                    'category_name': dict(Problem.Difficulty.choices)[data['difficulty']],
                },
            )
            if created:
                created_problems += 1
            else:
                problem.description = _problem_description(data)
                problem.time_limit = data['time_limit']
                problem.memory_limit = data['memory_limit']
                problem.difficulty = data['difficulty']
                problem.category_name = dict(Problem.Difficulty.choices)[data['difficulty']]
                problem.save(update_fields=[
                    'description', 'time_limit', 'memory_limit', 'difficulty', 'category_name',
                ])

            for tag_name in data['tags']:
                tag, _ = ProblemTag.objects.get_or_create(
                    name=tag_name,
                    defaults={'slug': slugify(tag_name) or 'tag'},
                )
                problem.tags.add(tag)

            for case_index, case_input in enumerate(data['tests'], start=1):
                generated_output = _run_reference_solution(data, case_input)
                test_case, case_created = TestCase.objects.get_or_create(
                    problem=problem,
                    input_data=case_input,
                    defaults={'expected_output': generated_output},
                )
                if not case_created and test_case.expected_output.strip() != generated_output:
                    test_case.expected_output = generated_output
                    test_case.save(update_fields=['expected_output'])
                if case_created:
                    created_test_cases += 1

            if not problem.test_cases.exists():
                raise CommandError(f"No test cases saved for '{data['title']}'.")
            seeded_problems.append(problem)

        now = timezone.now()
        contest, contest_created = Contest.objects.get_or_create(
            title='Birinchi musobaqa',
            defaults={
                'description': 'Boshlang‘ich masalalar bo‘yicha sinov musobaqasi.',
                'start_time': now - timedelta(days=1),
                'end_time': now + timedelta(days=1),
            },
        )
        if not contest_created:
            contest.description = 'Boshlang‘ich masalalar bo‘yicha sinov musobaqasi.'
            contest.start_time = now - timedelta(days=1)
            contest.end_time = now + timedelta(days=1)
            contest.save(update_fields=['description', 'start_time', 'end_time'])
        contest.problems.set(seeded_problems[:4])

        self.stdout.write(self.style.SUCCESS(
            f"Seed complete: {len(seeded_problems)} problems, {created_problems} newly created, "
            f"{created_test_cases} newly created test cases, contest {'created' if contest_created else 'updated'} "
            f"with {contest.problems.count()} problems."
        ))

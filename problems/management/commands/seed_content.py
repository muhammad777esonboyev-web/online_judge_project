import html

from django.core.management.base import BaseCommand
from django.db import transaction

from problems.models import Algorithm, BlogPost, RoadmapStep


def code(lang, source):
    """Kod namunasini xavfsiz <pre><code> blokiga aylantiradi."""
    return '<pre><code class="language-%s">%s</code></pre>' % (lang, html.escape(source.strip('\n')))


def join(*parts):
    return '\n'.join(parts)


ALGORITHMS = [
    {
        'slug': 'ikkilik-qidiruv',
        'title': 'Ikkilik qidiruv',
        'level': 'easy',
        'tags': 'qidiruv, massiv, saralangan',
        'summary': 'Saralangan massivda elementni har qadamda qidiruv oralig‘ini ikki barobar qisqartirib topish usuli.',
        'body': join(
            '<h2>G‘oya</h2>',
            '<p>Massiv o‘sish tartibida saralangan bo‘lsa, o‘rtadagi elementni tekshirib, qidirilayotgan qiymat chap yoki o‘ng yarmida ekanini aniqlaymiz va ikkinchi yarmini tashlab yuboramiz. Har qadamda oralik ikki barobar qisqaradi.</p>',
            '<h2>Murakkablik</h2>',
            '<ul><li>Vaqt: O(log n)</li><li>Xotira: O(1)</li></ul>',
            '<h2>Muhim eslatma</h2>',
            '<p>Eng ko‘p xato chegaralarda bo‘ladi. Quyidagi variant "birinchi mos keluvchi o‘rinni" topadi: oraliq yarim ochiq <code>[lo, hi)</code>.</p>',
            '<h3>Python</h3>',
            code('python', """
def lower_bound(a, x):
    # a[i] >= x bo'ladigan birinchi i ni qaytaradi
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo

# Tayyor variant: from bisect import bisect_left
"""),
            '<h3>C++</h3>',
            code('cpp', """
int lowerBound(const vector<int>& a, int x) {
    int lo = 0, hi = (int)a.size();
    while (lo < hi) {
        int mid = lo + (hi - lo) / 2;
        if (a[mid] < x) lo = mid + 1;
        else hi = mid;
    }
    return lo;
}
// Tayyor variant: lower_bound(a.begin(), a.end(), x)
"""),
        ),
    },
    {
        'slug': 'saralash-asoslari',
        'title': 'Saralash asoslari',
        'level': 'easy',
        'tags': 'saralash, massiv',
        'summary': 'Elementlarni tartiblash: sodda usullar va amalda ishlatiladigan tayyor saralash funksiyalari.',
        'body': join(
            '<h2>G‘oya</h2>',
            '<p>Sodda usullar (pufakchali, tanlab saralash) O(n²) vaqt oladi va asosan o‘rganish uchun kerak. Musobaqalarda kutubxonadagi saralash ishlatiladi: u O(n log n) vaqtda ishlaydi.</p>',
            '<h2>Murakkablik</h2>',
            '<ul><li>Kutubxona saralashi: O(n log n)</li><li>Pufakchali saralash: O(n²)</li></ul>',
            '<h2>Maxsus tartib</h2>',
            '<p>Ko‘pincha juftliklarni biror maydon bo‘yicha saralash kerak bo‘ladi. Buning uchun kalit yoki taqqoslash funksiyasi beriladi.</p>',
            '<h3>Python</h3>',
            code('python', """
a = [5, 2, 9, 1]
a.sort()                      # o'sish tartibida
a.sort(reverse=True)          # kamayish tartibida

pairs = [(3, 'b'), (1, 'a'), (3, 'a')]
pairs.sort(key=lambda p: (-p[0], p[1]))   # avval 1-maydon kamayishi, keyin 2-maydon o'sishi
"""),
            '<h3>C++</h3>',
            code('cpp', """
vector<int> a = {5, 2, 9, 1};
sort(a.begin(), a.end());                 // o'sish tartibida
sort(a.begin(), a.end(), greater<int>()); // kamayish tartibida

vector<pair<int, char>> p = {{3, 'b'}, {1, 'a'}, {3, 'a'}};
sort(p.begin(), p.end(), [](const auto& x, const auto& y) {
    if (x.first != y.first) return x.first > y.first;
    return x.second < y.second;
});
"""),
        ),
    },
    {
        'slug': 'prefiks-yigindilar',
        'title': 'Prefiks yig‘indilar',
        'level': 'easy',
        'tags': 'massiv, yig‘indi, oldindan hisoblash',
        'summary': 'Massivning istalgan oralig‘idagi yig‘indini O(1) vaqtda topish uchun oldindan hisoblash usuli.',
        'body': join(
            '<h2>G‘oya</h2>',
            '<p><code>pref[i]</code> — massivning dastlabki i ta elementi yig‘indisi. Shunda <code>l</code> dan <code>r</code> gacha (0 dan boshlab, oxirgisi ham kiradi) yig‘indi <code>pref[r + 1] - pref[l]</code> bo‘ladi.</p>',
            '<h2>Murakkablik</h2>',
            '<ul><li>Tayyorlash: O(n)</li><li>Har bir so‘rov: O(1)</li></ul>',
            '<h3>Python</h3>',
            code('python', """
a = [3, 1, 4, 1, 5]
pref = [0] * (len(a) + 1)
for i, v in enumerate(a):
    pref[i + 1] = pref[i] + v

def range_sum(l, r):
    return pref[r + 1] - pref[l]

print(range_sum(1, 3))  # 1 + 4 + 1 = 6
"""),
            '<h3>C++</h3>',
            code('cpp', """
vector<long long> pref(n + 1, 0);
for (int i = 0; i < n; i++) pref[i + 1] = pref[i] + a[i];

auto rangeSum = [&](int l, int r) { return pref[r + 1] - pref[l]; };
"""),
        ),
    },
    {
        'slug': 'ikki-korsatkich',
        'title': 'Ikki ko‘rsatkich usuli',
        'level': 'medium',
        'tags': 'massiv, ikki ko‘rsatkich, saralangan',
        'summary': 'Massiv bo‘ylab ikkita indeksni harakatlantirib, ikki sikl o‘rniga bitta o‘tishda javob topish.',
        'body': join(
            '<h2>G‘oya</h2>',
            '<p>Ikkita indeks (odatda chapdan va o‘ngdan) tegishli shartga qarab bir-biriga yaqinlashtiriladi. Har bir indeks massiv bo‘ylab bir martadan o‘tgani uchun vaqt chiziqli bo‘ladi.</p>',
            '<h2>Misol</h2>',
            '<p>Saralangan massivda yig‘indisi berilgan songa teng ikki element bormi?</p>',
            '<h2>Murakkablik</h2>',
            '<ul><li>Vaqt: O(n)</li><li>Xotira: O(1)</li></ul>',
            '<h3>Python</h3>',
            code('python', """
def has_pair(a, target):
    i, j = 0, len(a) - 1
    while i < j:
        s = a[i] + a[j]
        if s == target:
            return True
        if s < target:
            i += 1
        else:
            j -= 1
    return False
"""),
            '<h3>C++</h3>',
            code('cpp', """
bool hasPair(const vector<int>& a, int target) {
    int i = 0, j = (int)a.size() - 1;
    while (i < j) {
        long long s = (long long)a[i] + a[j];
        if (s == target) return true;
        if (s < target) i++;
        else j--;
    }
    return false;
}
"""),
        ),
    },
    {
        'slug': 'bfs-va-dfs',
        'title': 'BFS va DFS',
        'level': 'medium',
        'tags': 'graflar, bfs, dfs',
        'summary': 'Graflarni aylanib chiqishning ikki asosiy usuli: kenglik bo‘yicha (BFS) va chuqurlik bo‘yicha (DFS) qidiruv.',
        'body': join(
            '<h2>G‘oya</h2>',
            '<p>Graf qo‘shnilik ro‘yxati bilan saqlanadi. <strong>BFS</strong> navbat yordamida cho‘qqilarni boshlang‘ich cho‘qqidan masofasi oshib borish tartibida ko‘radi, shuning uchun og‘irliksiz grafda eng qisqa yo‘lni topadi. <strong>DFS</strong> avval imkon qadar chuqurga boradi, keyin ortga qaytadi; komponentlarni topish va tsikllarni aniqlashda qulay.</p>',
            '<h2>Murakkablik</h2>',
            '<ul><li>Vaqt: O(V + E)</li><li>Xotira: O(V)</li></ul>',
            '<h3>Python</h3>',
            code('python', """
from collections import deque

def bfs(graph, start):
    dist = {start: 0}
    queue = deque([start])
    while queue:
        v = queue.popleft()
        for u in graph[v]:
            if u not in dist:
                dist[u] = dist[v] + 1
                queue.append(u)
    return dist

def dfs(graph, v, seen):
    seen.add(v)
    for u in graph[v]:
        if u not in seen:
            dfs(graph, u, seen)
"""),
            '<h3>C++</h3>',
            code('cpp', """
vector<int> bfs(const vector<vector<int>>& g, int s) {
    vector<int> dist(g.size(), -1);
    queue<int> q;
    dist[s] = 0;
    q.push(s);
    while (!q.empty()) {
        int v = q.front(); q.pop();
        for (int u : g[v]) {
            if (dist[u] == -1) {
                dist[u] = dist[v] + 1;
                q.push(u);
            }
        }
    }
    return dist;
}

void dfs(const vector<vector<int>>& g, int v, vector<bool>& seen) {
    seen[v] = true;
    for (int u : g[v]) if (!seen[u]) dfs(g, u, seen);
}
"""),
        ),
    },
    {
        'slug': 'eratosfen-galviri',
        'title': 'Eratosfen g‘alviri',
        'level': 'medium',
        'tags': 'matematika, tub sonlar',
        'summary': 'N gacha bo‘lgan barcha tub sonlarni tez topish usuli.',
        'body': join(
            '<h2>G‘oya</h2>',
            '<p>2 dan boshlab har bir tub sonning karralarini "murakkab" deb belgilaymiz. Belgilanmay qolgan sonlar tub bo‘ladi. Karralarni belgilashni p*p dan boshlash kifoya.</p>',
            '<h2>Murakkablik</h2>',
            '<ul><li>Vaqt: O(n log log n)</li><li>Xotira: O(n)</li></ul>',
            '<h3>Python</h3>',
            code('python', """
def sieve(n):
    is_prime = bytearray([1]) * (n + 1)
    is_prime[0:2] = b'\\x00\\x00'
    p = 2
    while p * p <= n:
        if is_prime[p]:
            for k in range(p * p, n + 1, p):
                is_prime[k] = 0
        p += 1
    return [i for i in range(2, n + 1) if is_prime[i]]
"""),
            '<h3>C++</h3>',
            code('cpp', """
vector<int> sieve(int n) {
    vector<bool> isPrime(n + 1, true);
    isPrime[0] = false;
    if (n >= 1) isPrime[1] = false;
    for (long long p = 2; p * p <= n; p++)
        if (isPrime[p])
            for (long long k = p * p; k <= n; k += p) isPrime[k] = false;
    vector<int> primes;
    for (int i = 2; i <= n; i++) if (isPrime[i]) primes.push_back(i);
    return primes;
}
"""),
        ),
    },
    {
        'slug': 'ekub-va-modul-arifmetikasi',
        'title': 'EKUB va modul arifmetikasi',
        'level': 'medium',
        'tags': 'matematika, ekub, modul',
        'summary': 'Evklid algoritmi, modul bo‘yicha darajaga oshirish va teskari elementni topish.',
        'body': join(
            '<h2>Evklid algoritmi</h2>',
            '<p><code>gcd(a, b) = gcd(b, a % b)</code>, <code>b = 0</code> bo‘lganda javob <code>a</code>. Vaqt: O(log min(a, b)).</p>',
            '<h2>Modul bo‘yicha daraja</h2>',
            '<p>Katta darajalarni modul bilan hisoblashda har qadamda natijani modulga keltirish va darajani yarmiga bo‘lish (tezkor darajaga oshirish) ishlatiladi. Vaqt: O(log b).</p>',
            '<h2>Teskari element</h2>',
            '<p>Modul m tub son bo‘lsa, a ning teskarisi <code>a^(m-2) mod m</code> ga teng (Ferma teoremasi). Bu bo‘lishni modul bo‘yicha bajarishga imkon beradi.</p>',
            '<h3>Python</h3>',
            code('python', """
from math import gcd

def mod_pow(a, b, m):
    result = 1
    a %= m
    while b > 0:
        if b & 1:
            result = result * a % m
        a = a * a % m
        b >>= 1
    return result

# Tayyor variant: pow(a, b, m)
def mod_inverse(a, m):   # m tub bo'lishi kerak
    return pow(a, m - 2, m)
"""),
            '<h3>C++</h3>',
            code('cpp', """
long long modPow(long long a, long long b, long long m) {
    long long result = 1;
    a %= m;
    while (b > 0) {
        if (b & 1) result = result * a % m;
        a = a * a % m;
        b >>= 1;
    }
    return result;
}

long long modInverse(long long a, long long m) { // m tub bo'lishi kerak
    return modPow(a, m - 2, m);
}
// EKUB: std::gcd(a, b) (#include <numeric>)
"""),
        ),
    },
    {
        'slug': 'dinamik-dasturlash-asoslari',
        'title': 'Dinamik dasturlash asoslari',
        'level': 'hard',
        'tags': 'dp, dinamik dasturlash',
        'summary': 'Masalani kichik qismmasalalarga bo‘lib, har birini bir marta hisoblab, natijani qayta ishlatish usuli.',
        'body': join(
            '<h2>G‘oya</h2>',
            '<p>Dinamik dasturlashda (DP) uch narsani aniqlash kerak: <strong>holat</strong> (dp[i] nimani anglatadi), <strong>o‘tish</strong> (dp[i] oldingi holatlardan qanday hisoblanadi) va <strong>boshlang‘ich qiymatlar</strong>.</p>',
            '<h2>Misol: eng kam tangalar</h2>',
            '<p>Berilgan tanga nominallari bilan S summani eng kam nechta tanga bilan yig‘ish mumkin? <code>dp[s]</code> — s summa uchun eng kam tanga soni, o‘tish: <code>dp[s] = min(dp[s - c] + 1)</code>.</p>',
            '<h2>Murakkablik</h2>',
            '<ul><li>Vaqt: O(S · k), k — nominallar soni</li><li>Xotira: O(S)</li></ul>',
            '<h3>Python</h3>',
            code('python', """
def min_coins(coins, target):
    INF = 10 ** 9
    dp = [0] + [INF] * target
    for s in range(1, target + 1):
        for c in coins:
            if c <= s and dp[s - c] + 1 < dp[s]:
                dp[s] = dp[s - c] + 1
    return dp[target] if dp[target] < INF else -1
"""),
            '<h3>C++</h3>',
            code('cpp', """
int minCoins(const vector<int>& coins, int target) {
    const int INF = 1e9;
    vector<int> dp(target + 1, INF);
    dp[0] = 0;
    for (int s = 1; s <= target; s++)
        for (int c : coins)
            if (c <= s && dp[s - c] + 1 < dp[s]) dp[s] = dp[s - c] + 1;
    return dp[target] >= INF ? -1 : dp[target];
}
"""),
        ),
    },
]


ROADMAP = [
    (1, 'Dasturlash asoslari',
     'Tanlagan tilingizda (Python 3, C++ yoki C) kirish-chiqish, o‘zgaruvchilar, shartlar va sikllarni o‘rganing. Maqsad: oddiy masalani boshidan oxirigacha mustaqil yechish.',
     None),
    (2, 'Massivlar va satrlar',
     'Massiv va satrlar bilan ishlash, ichma-ich sikllar va oraliq yig‘indilarini oldindan hisoblash.',
     'prefiks-yigindilar'),
    (3, 'Saralash',
     'Tayyor saralash funksiyalari, maxsus tartib va saralashdan keyin javob topish usullari.',
     'saralash-asoslari'),
    (4, 'Qidiruv',
     'Ikkilik qidiruv va uni chegaralar bilan xatosiz yozish.',
     'ikkilik-qidiruv'),
    (5, 'Ikki ko‘rsatkich',
     'Saralangan massivlar va oraliqlar bilan chiziqli vaqtda ishlash.',
     'ikki-korsatkich'),
    (6, 'Tub sonlar',
     'Tub sonlarni tez topish va sonlarning xossalari bilan ishlash.',
     'eratosfen-galviri'),
    (7, 'EKUB va modul arifmetikasi',
     'Evklid algoritmi, modul bo‘yicha amallar va tezkor darajaga oshirish.',
     'ekub-va-modul-arifmetikasi'),
    (8, 'Graflar',
     'Graflarni saqlash, BFS va DFS bilan aylanib chiqish, eng qisqa yo‘llar.',
     'bfs-va-dfs'),
    (9, 'Dinamik dasturlash',
     'Holat va o‘tishni aniqlash, klassik DP masalalari.',
     'dinamik-dasturlash-asoslari'),
]


BLOG_SLUG = 'cyberlab-da-qanday-boshlash'
BLOG_TITLE = 'CyberLab’da qanday boshlash kerak'
BLOG_BODY = join(
    '<p>CyberLab — dasturlash masalalarini yechish, musobaqalarda qatnashish va reytingni oshirish uchun platforma. Bu maqola birinchi haftangizni rejalashtirishga yordam beradi.</p>',
    '<h2>Birinchi qadamlar</h2>',
    '<ol>'
    '<li>Ro‘yxatdan o‘ting va profilingizni oching.</li>'
    '<li>"Masalalar" bo‘limida qiyinlik filtri orqali eng oson masalalardan boshlang.</li>'
    '<li>Tilni tanlang: Python 3, C++ yoki C. Har bir til uchun tayyor boshlang‘ich shablon bor.</li>'
    '<li>Kod ishga tushirish yoqilgan paytda avval "Sinab ko‘rish" bilan namunalarni tekshiring, keyin yuboring.</li>'
    '<li>"Urinishlar" bo‘limida natijalaringizni va holatini kuzating.</li>'
    '</ol>',
    '<h2>Algoritmlar va yo‘l xaritasi</h2>',
    '<p>"Yo‘l xaritasi" bo‘limida mavzular tartib bilan berilgan: asoslardan boshlab saralash, qidiruv, matematika, graflar va dinamik dasturlashgacha. Har bir bosqich "Algoritmlar" bo‘limidagi tegishli maqolaga bog‘langan.</p>',
    '<h2>Musobaqalar va reyting</h2>',
    '<p>Musobaqalar vaqt bilan cheklangan va natijalar jadvali bilan boradi. Musobaqa tugagach, ishtirokchilar reytingi Elo usulida hisoblanadi. Boshlang‘ich reyting 1200.</p>',
    '<h2>Foydali odatlar</h2>',
    '<ul>'
    '<li>Har kuni kamida bitta masala yeching: faollik kalendari profilingizda ko‘rinadi.</li>'
    '<li>Xato javob olsangiz, avval kichik testlarni qo‘lda o‘ylab ko‘ring.</li>'
    '<li>Yechilgan masalani keyinroq boshqa usulda qayta yechib ko‘ring.</li>'
    '</ul>',
)


class Command(BaseCommand):
    help = "Boshlang'ich algoritm, yo'l xaritasi va blog yozuvlarini qo'shadi (takroran ishga tushirsa ham dublikat yaratmaydi)."

    @transaction.atomic
    def handle(self, *args, **options):
        algorithms = {}
        created_algorithms = 0
        for item in ALGORITHMS:
            algorithm, created = Algorithm.objects.get_or_create(
                slug=item['slug'],
                defaults={
                    'title': item['title'],
                    'summary': item['summary'],
                    'body': item['body'],
                    'level': item['level'],
                    'tags': item['tags'],
                    'status': Algorithm.Status.PUBLISHED,
                },
            )
            algorithms[item['slug']] = algorithm
            created_algorithms += int(created)

        created_steps = 0
        for order, title, description, algorithm_slug in ROADMAP:
            _, created = RoadmapStep.objects.get_or_create(
                title=title,
                defaults={
                    'order': order,
                    'description': description,
                    'algorithm': algorithms.get(algorithm_slug) if algorithm_slug else None,
                    'status': RoadmapStep.Status.PUBLISHED,
                },
            )
            created_steps += int(created)

        _, blog_created = BlogPost.objects.get_or_create(
            slug=BLOG_SLUG,
            defaults={
                'title': BLOG_TITLE,
                'body': BLOG_BODY,
                'category': BlogPost.Category.ARTICLE,
                'status': BlogPost.Status.PUBLISHED,
            },
        )

        self.stdout.write(self.style.SUCCESS(
            'Tayyor. Yangi algoritmlar: %d, yo\'l xaritasi bosqichlari: %d, blog maqolalari: %d.'
            % (created_algorithms, created_steps, int(blog_created))
        ))
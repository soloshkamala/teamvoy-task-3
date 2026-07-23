# HW3 — AI-Native CRM (наскрізний проєкт)

**Модуль:** W3 (AI Agents + CRM Backend)  
**Дедлайн:** +10 днів після лекції  
**Вага:** 100% модуля (+ до 20% бонусу ⭐)

Матеріали: **лекція (PDF)** + цей файл. Усе інше — ваш власний код.

## Суть завдання

Ви маєте **самостійно спроєктувати і зібрати**:

1. **Свого AI-агента** (tools, loop, trace, guardrails)
2. **Свою CRM / систему обліку** (схема БД + REST API + JWT)
3. **Інтеграцію**: агент керує **вашою** системою через HTTP (не mock)

Це **ваш** продукт.

**Сутності не обов’язкові такі самі, як у прикладі з лекції.**  
Не потрібно повторювати Company / Contact / Deal / Activity. Оберіть домен і модель **за власним розсудом** (поля, назви таблиць, relations — ваші).

Оцінюємо: нормалізована схема зі зв’язками, API з auth, агент, який реально створює/читає дані в БД.

```
NL-бриф → ваш AI-агент (tools) → ваша CRM API → PostgreSQL
```

---

## Приклад з лекції (лише ідея домену)

На лекції показано **один** варіант sales-CRM. Це **не** обов’язкова схема ДЗ.

| Entity (приклад з лекції) | Поля (приклад) | Relations (приклад) |
|---------------------------|----------------|---------------------|
| Company | name, domain | 1 → N Contact, Deal |
| Contact | name, email, role | N → 1 Company |
| Deal | title, stage, amount | N → 1 Company; 1 → N Activity |
| Activity | type, note, due_at | N → 1 Deal |
| User | email, password, role | auth |

Демо-сценарій з лекції: онбординг клієнта (company → contact → deal → activity).

**Інші домени — ок і навіть бажані**, наприклад:

| Домен | Можливі сутності (ідеї, не шаблон) |
|-------|-------------------------------------|
| Рекрутинг | Employer → Vacancy → Candidate → Interview |
| Support | Account → Ticket → Comment → SLA |
| Освіта | School → Course → Student → Enrollment |
| Event / venue | Venue → Event → Booking → Guest |
| Logistics | Carrier → Shipment → Stop → Incident |

> Повтор схеми з лекції 1:1 без власного дизайну = слабке виконання. Краще своя модель під свій сценарій.

---

## Стек

**Агент:** Python 3.11+, OpenAI Agents SDK (або LangGraph).  

**Бекенд (CRM API):** мова **на ваш вибір** — Node.js, Go, Python, Java, тощо.  
**Пріоритет / рекомендовано:** Node.js 20+ (Express або інший фреймворк) — так легше звірятись із лекцією.  
Якщо берете іншу мову — ті самі вимоги: Postgres, ORM або SQL-migrations, JWT, валідація входу, тести, HTTP API для агента.

> Агент і API спілкуються по **HTTP** — стек бекенду може відрізнятися від агента.

---

## Мілстоун 1 — Agent core (25%)

Агент з agent loop і **мінімум 3 tools** (спершу можна mock/SQLite під **ваш** домен):

- search / list (знайти сутність)
- read (прочитати пов’язані дані)
- write або draft (створити запис **або** підготувати текст на основі даних)

Обов’язково:
- multi-step сценарій (≥3 кроки) без ручного втручання
- **trace** кожного tool call (`logs/trace.jsonl` або аналог)
- **guardrails:** max steps, allowlist tools, timeout на tool
- README: як запустити + 2 приклади запитів

**Не здавайте** RAG Q&A бот без agent loop.

---

## Мілстоун 2 — Ваша CRM backend (35%)

Спроєктуйте **свою** схему і REST API під **свій** домен.  
Company / Contact / Deal — лише один з можливих наборів; ваш може бути зовсім іншим.

### Вимоги до моделі (не конкретні назви таблиць)

- Мінімум **4 бізнес-сутності** + `users` (auth) — назви **ваші**
- Є **relations** (FK): принаймні два зв’язки `1:N` (або еквівалент)
- Схема **нормалізована** (не дублювати «ім’я батьківської» сутності скрізь)
- Migrations + seed з демо-даними **вашого** домену

### Вимоги до API

- `POST /auth/login` (public) → JWT
- Protected routes (Bearer) для read + create основних ресурсів
- Мінімум: list/search + create для ключових сутностей (агент має змогти «заонбордити» кейс у **вашому** домені)
- Валідація входу, структуровані помилки `{ error, message }` / `{ error, detail }` (або еквівалент)
- `.env` у `.gitignore`, є `.env.example`

Назви endpoints — **ваші** (`/tickets`, `/candidates`, `/shipments`, …).  
Endpoints з sales-прикладу лекції (`/companies`, `/contacts`, …) копіювати **не треба**.

---

## Мілстоун 3 — Integration + capstone (40%)

Агент підключений до **вашого реального API** (не mock):

- read-tools **і** write-tools
- auth (login → token) під капотом або окремим кроком
- агент використовує `id`, повернені create-кроками, у наступних tools

### Capstone (обов’язковий demo)

Придумайте **свій** природномовний бриф під ваш домен (онбординг / створення кейсу з кількома пов’язаними записами).

Агент має виконати ланцюг **кілька create → summary/read**, з перевіркою в БД:

- створені записи існують
- FK / relations коректні
- немає очевидних дублікатів від одного запуску

Trace → `logs/capstone-trace.jsonl` (agent steps + HTTP statuses).

**Приклад брифу з лекції** (sales-домен; для ДЗ пишіть **свій**):

```
Онбордь нового клієнта: компанія "Nova Retail" (nova.example),
контакт Olena Kovalenko (COO, olena@nova.example),
відкрий deal "POS Rollout" на 30000 у стадії active
і заплануй activity "call" на завтра. Потім покажи підсумок.
```

Для іншого домену — такий самий стиль, але **свої** сутності, наприклад:  
«Створи vacancy Backend Engineer у Acme, додай кандидата …, заплановане interview …».

---

## ⭐ Бонус — GraphQL (до +20%)

Додайте GraphQL **поверх вашого** домену та JWT (додатково до REST), не замість нього.

- `POST /graphql`, Bearer auth, unauth → зрозуміла помилка
- Queries + Mutations під **ваші** сутності
- Nested resolvers по relations
- Опційно: capstone через GraphQL-tool **або** DataLoader (N+1)

| Критерій | Бонус |
|----------|-------|
| Queries + JWT | +10% |
| Mutations + nested resolvers | +5% |
| Capstone через GraphQL **або** DataLoader | +5% |

Бонус лише якщо основний проєкт (REST + інтеграція) виконано.

---

## AI-Native вимога

- feature-гілки, невеликі PR, атомарні коміти, code review
- у PR-описі: **як використовували AI** під час розробки (2–3 промпти)

---

## Тести

- 3+ API tests: login, protected list, create
- 1 integration / скрипт capstone з перевіркою стану БД

### Agent evaluation (golden case)

- очікувані tools у розумному порядку (по trace)
- `id` з create використані далі
- фінальний стан БД коректний
- немає зайвих write від одного запуску

---

## Структура репозиторію (орієнтир)

```
week3-ai-native-crm/
├── agent/            # ваш агент
├── api/              # ваша CRM API
├── docker-compose.yml
├── logs/
└── README.md         # домен, схема, як запустити, capstone-команда
```

---

## Критерії приймання (Done =)

- [ ] Власний домен описаний у README (сутності + relations) — **не обов’язково** як у sales-прикладі лекції
- [ ] Agent core: multi-step, trace, guardrails
- [ ] Backend: нормалізована схема + migrations, CRUD (incl. create), JWT
- [ ] Integration: агент працює з **вашим** API (не mock)
- [ ] Capstone відтворюється; дані в БД коректні
- [ ] Trace end-to-end
- [ ] Тести проходять
- [ ] README + PR з AI-native нотатками
- [ ] ⭐ (опційно) GraphQL

---

## Здача

Pull Request `[HW3]` + demo 2–3 хв (або live).  
У README явно напишіть: **ваш домен**, сутності, і (за бажанням) чим відрізняється від sales-прикладу з лекції — інший домен це нормально і вітається.

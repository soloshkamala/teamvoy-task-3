# HealthFlow — AI-Powered Medical CRM & ReAct Agent

HealthFlow is an AI-native Medical CRM system built on a secure REST API backend and powered by an autonomous Python ReAct (Reasoning + Acting) Agent. The system enables conversational management of doctors, patients, appointments, and prescriptions with strict safety guardrails and multi-interface support (Web UI & CLI).

---

## Key Features

- **Autonomous ReAct Agent:** Uses Groq (`openai/gpt-oss-120b`) with tool-calling capabilities to perform complex multi-step CRM operations.
- **Strict Guardrails & Safe Deletion:** Requires explicit user confirmation before deleting any record to prevent accidental data loss.
- **Dynamic Entity Identification:** Resolves patient and doctor IDs by full name automatically, asking for disambiguation (license number, phone, or date of birth) only when duplicate names exist.
- **Structured Audit Logging:** Writes JSONL execution traces (`trace.jsonl`, `capstone-trace.jsonl`) for every tool invocation and API response.
- **Dual Interface:** Embedded HTTP server providing a clean Web UI alongside an interactive CLI.

---

## Tech Stack

### Backend API
- **Runtime:** Node.js, Express
- **ORM & Database:** Prisma ORM, PostgreSQL
- **Security:** JWT Authentication
- **API Formats:** REST API, GraphQL (Apollo Server)

### AI Agent & Web Server
- **Language & Framework:** Python 3.10+, `http.server`, `requests`
- **LLM Engine:** Groq API (`openai/gpt-oss-120b`)
- **Environment Management:** `python-dotenv`

---

## Domain Model

[User] (Auth)
│
├── [Doctor] (1) ─── (N) ─── [Patient]
│       │                        │
│       └───────┐        ┌───────┘
│               ▼        ▼
└───────────── [Appointment] (1) ─── (N) ─── [Prescription]


- **Doctor:** Professional record containing `fullName`, `specialty`, and mandatory `licenseNumber`.
- **Patient:** Linked to a primary Doctor; contains `fullName`, `dob`, `phone`, and `email`.
- **Appointment:** Scheduled visit connecting a Doctor and Patient with a `scheduledAt` timestamp, `reason`, and `status`.
- **Prescription:** Linked to an Appointment; specifies `medication`, `dosage`, and `notes`.

---

## REST API Reference

### Authentication
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/login` | Authenticates user and returns JWT token |

### Doctors (`/api/doctors`)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/doctors` | Retrieve all doctors |
| `POST` | `/api/doctors` | Create new doctor (`licenseNumber` required) |
| `DELETE` | `/api/doctors/:id` | Delete doctor by ID |

### Patients (`/api/patients`)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/patients` | Retrieve all patients |
| `GET` | `/api/patients/:id` | Get patient details by ID |
| `POST` | `/api/patients` | Create or fetch patient |
| `DELETE` | `/api/patients/:id` | Delete patient by ID |

### Appointments (`/api/appointments`)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/appointments` | List all appointments |
| `GET` | `/api/appointments/:id` | Get appointment details by ID |
| `POST` | `/api/appointments` | Schedule a new appointment |
| `DELETE` | `/api/appointments/:id` | Cancel/delete appointment |

### Prescriptions (`/api/prescriptions`)
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/prescriptions` | Issue a prescription for an appointment |
| `DELETE` | `/api/prescriptions/:id` | Delete prescription by ID |

---

## Agent System Architecture & Safety Rules

### Agent Tools (`ALLOWED_TOOLS`)
The Python agent communicates with the backend strictly through validated functions:
`login`, `get_doctors`, `create_doctor`, `delete_doctor`, `get_patients`, `get_patient`, `create_patient`, `delete_patient`, `get_appointments`, `get_appointment`, `create_appointment`, `delete_appointment`, `create_prescription`, `delete_prescription`.

### Safety & Execution Rules
1. **Safe Deletion Protocol:** The agent searches for records first, presents entity details (Name, ID, Specialty/DOB) to the user, and waits for explicit user confirmation before executing any `delete_*` tool.
2. **License Number Requirement:** `license_number` cannot be hallucinated or omitted when creating a doctor. The agent will prompt the user if it is missing.
3. **Context Memory:** Automatically retains and reuses `last_doctor`, `last_patient`, and `last_appointment` across conversation turns to reduce friction.

---

## Getting Started

### 1. Prerequisites
- Node.js (v18+)
- Python (v3.10+)
- PostgreSQL database instance
- Groq API Key

### 2. Environment Setup
Create a `.env` file in the root directory:

```env
# Backend Settings
PORT=4000
DATABASE_URL="postgresql://user:password@localhost:5432/healthflow"
JWT_SECRET="your_jwt_secret_key"

# Agent Settings
API_BASE_URL="http://localhost:4000"
GROQ_API_KEY="your_groq_api_key"
GROQ_MODEL="openai/gpt-oss-120b"
ADMIN_EMAIL="admin@healthflow.com"
ADMIN_PASSWORD="admin123"
3. Run Backend API
Bash
# Install Node dependencies
npm install

# Run database migrations
npx prisma migrate dev

# Start Node server
npm start
4. Run AI Agent
Option A: Interactive CLI Mode

Bash
python agent/agent.py
Option B: Web UI Server Mode (Port 8000)

Bash
python agent/agent.py --server
Then open your browser and navigate to http://localhost:8000.

Audit Logs & Observability
Every action taken by the agent is logged in JSONL format inside the logs/ directory:

logs/trace.jsonl

logs/capstone-trace.jsonl

Each log record includes a UTC timestamp, step count, tool name, HTTP status code, and raw execution details for auditing.


---

# HealthFlow — AI-Powered Medical CRM & ReAct Agent

HealthFlow is an AI-native Medical CRM system built on a secure REST API backend and powered by an autonomous Python ReAct (Reasoning + Acting) Agent. The system enables conversational management of doctors, patients, appointments, and prescriptions with strict safety guardrails and multi-interface support (Web UI & CLI).

---

## Key Features

- **Autonomous ReAct Agent:** Uses Groq (`openai/gpt-oss-120b`) with tool-calling capabilities to perform complex multi-step CRM operations.
- **Strict Guardrails & Safe Deletion:** Requires explicit user confirmation before deleting any record to prevent accidental data loss.
- **Dynamic Entity Identification:** Resolves patient and doctor IDs by full name automatically, asking for disambiguation (license number, phone, or date of birth) only when duplicate names exist.
- **Structured Audit Logging:** Writes JSONL execution traces (`trace.jsonl`, `capstone-trace.jsonl`) for every tool invocation and API response.
- **Dual Interface:** Embedded HTTP server providing a clean Web UI alongside an interactive CLI.

---

## Tech Stack

### Backend API
- **Runtime:** Node.js, Express
- **ORM & Database:** Prisma ORM, PostgreSQL
- **Security:** JWT Authentication
- **API Formats:** REST API, GraphQL (Apollo Server)

### AI Agent & Web Server
- **Language & Framework:** Python 3.10+, `http.server`, `requests`
- **LLM Engine:** Groq API (`openai/gpt-oss-120b`)
- **Environment Management:** `python-dotenv`

---

## Domain Model

[User] (Auth)
│
├── [Doctor] (1) ─── (N) ─── [Patient]
│       │                        │
│       └───────┐        ┌───────┘
│               ▼        ▼
└───────────── [Appointment] (1) ─── (N) ─── [Prescription]


- **Doctor:** Professional record containing `fullName`, `specialty`, and mandatory `licenseNumber`.
- **Patient:** Linked to a primary Doctor; contains `fullName`, `dob`, `phone`, and `email`.
- **Appointment:** Scheduled visit connecting a Doctor and Patient with a `scheduledAt` timestamp, `reason`, and `status`.
- **Prescription:** Linked to an Appointment; specifies `medication`, `dosage`, and `notes`.

---

## REST API Reference

### Authentication
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/auth/login` | Authenticates user and returns JWT token |

### Doctors (`/api/doctors`)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/doctors` | Retrieve all doctors |
| `POST` | `/api/doctors` | Create new doctor (`licenseNumber` required) |
| `DELETE` | `/api/doctors/:id` | Delete doctor by ID |

### Patients (`/api/patients`)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/patients` | Retrieve all patients |
| `GET` | `/api/patients/:id` | Get patient details by ID |
| `POST` | `/api/patients` | Create or fetch patient |
| `DELETE` | `/api/patients/:id` | Delete patient by ID |

### Appointments (`/api/appointments`)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/appointments` | List all appointments |
| `GET` | `/api/appointments/:id` | Get appointment details by ID |
| `POST` | `/api/appointments` | Schedule a new appointment |
| `DELETE` | `/api/appointments/:id` | Cancel/delete appointment |

### Prescriptions (`/api/prescriptions`)
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/prescriptions` | Issue a prescription for an appointment |
| `DELETE` | `/api/prescriptions/:id` | Delete prescription by ID |

---

## Agent System Architecture & Safety Rules

### Agent Tools (`ALLOWED_TOOLS`)
The Python agent communicates with the backend strictly through validated functions:
`login`, `get_doctors`, `create_doctor`, `delete_doctor`, `get_patients`, `get_patient`, `create_patient`, `delete_patient`, `get_appointments`, `get_appointment`, `create_appointment`, `delete_appointment`, `create_prescription`, `delete_prescription`.

### Safety & Execution Rules
1. **Safe Deletion Protocol:** The agent searches for records first, presents entity details (Name, ID, Specialty/DOB) to the user, and waits for explicit user confirmation before executing any `delete_*` tool.
2. **License Number Requirement:** `license_number` cannot be hallucinated or omitted when creating a doctor. The agent will prompt the user if it is missing.
3. **Context Memory:** Automatically retains and reuses `last_doctor`, `last_patient`, and `last_appointment` across conversation turns to reduce friction.

---

## Getting Started

### 1. Prerequisites
- Node.js (v18+)
- Python (v3.10+)
- PostgreSQL database instance
- Groq API Key

### 2. Environment Setup
Create a `.env` file in the root directory:

```env
# Backend Settings
PORT=4000
DATABASE_URL="postgresql://user:password@localhost:5432/healthflow"
JWT_SECRET="your_jwt_secret_key"

# Agent Settings
API_BASE_URL="http://localhost:4000"
GROQ_API_KEY="your_groq_api_key"
GROQ_MODEL="openai/gpt-oss-120b"
ADMIN_EMAIL="admin@healthflow.com"
ADMIN_PASSWORD="admin123"
3. Run Backend API
Bash
# Install Node dependencies
npm install

# Run database migrations
npx prisma migrate dev

# Start Node server
npm start
4. Run AI Agent
Option A: Interactive CLI Mode

Bash
python agent/agent.py
Option B: Web UI Server Mode (Port 8000)

Bash
python agent/agent.py --server
Then open your browser and navigate to http://localhost:8000.

Audit Logs & Observability
Every action taken by the agent is logged in JSONL format inside the logs/ directory:

logs/trace.jsonl

logs/capstone-trace.jsonl

Each log record includes a UTC timestamp, step count, tool name, HTTP status code, and raw execution details for auditing.

import os
import json
import sys
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv
from groq import Groq
from http.server import HTTPServer, BaseHTTPRequestHandler

# 1. Завантаження конфігурацій
load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:4000")
LOGS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logs"))
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))

CAPSTONE_TRACE_FILE = os.path.join(LOGS_DIR, "capstone-trace.jsonl")
TRACE_FILE = os.path.join(LOGS_DIR, "trace.jsonl")

REQUEST_TIMEOUT = 10
MAX_STEPS = 12

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

ALLOWED_TOOLS = {
    "login",
    "get_doctors",
    "create_doctor",
    "delete_doctor",
    "get_patients",
    "get_patient",
    "create_patient",
    "delete_patient",
    "get_appointments",
    "get_appointment",
    "create_appointment",
    "delete_appointment",
    "create_prescription",
    "delete_prescription"
}

# 2. Оновлений Системний промпт
SYSTEM_PROMPT = """
You are an AI Medical CRM Assistant.

CRITICAL USER EXPERIENCE & IDENTIFICATION RULES:
- When identifying doctors or patients:
  1. First ask ONLY for the full name (ПІБ) if it is unknown.
  2. Search existing records by full name first using get_doctors / get_patients.
  3. If exactly one match is found, use its ID automatically without asking any extra questions.
  4. If multiple matches are found, ask the user for clarifying details (license number for doctors, date of birth or phone/email for patients).
  5. Never ask for license number, specialty, phone, email, or date of birth UNLESS needed to resolve ambiguity or to create a completely new record.

CREATING DOCTORS:
- license_number is strictly mandatory.
- Never generate, invent, or fake a license number.
- If license_number is missing, politely ask the user to provide it before calling create_doctor.

SAFE DELETION RULES:
Before deleting any record (doctor, patient, appointment, prescription):
1. First, search and find the specific entity.
2. Confirm the intention with the user by showing key details (e.g., Name, Specialty/DOB, ID).
3. Do NOT call any delete tool until the user explicitly confirms the action.

OTHER RULES:
- Never fabricate IDs or dates.
- Always use tool outputs from previous calls.
- Respond in Ukrainian concisely without emojis.
"""

# 3. Схема інструментів
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_doctors",
            "description": "Get list of all doctors in CRM.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_doctor",
            "description": "Create a new doctor. License number is REQUIRED. Never invent a license number. If the user didn't provide it, ask for it first.",
            "parameters": {
                "type": "object",
                "properties": {
                    "full_name": {"type": "string"},
                    "specialty": {"type": "string", "description": "Default to General Practice if unknown"},
                    "license_number": {"type": "string", "description": "Doctor license number (Mandatory)"}
                },
                "required": ["full_name", "license_number"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_doctor",
            "description": "Delete doctor by ID. Call only after user explicit confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "doctor_id": {"type": "string"}
                },
                "required": ["doctor_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_patients",
            "description": "Get list of all patients in CRM.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_patient",
            "description": "Get single patient details by ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {"type": "string"}
                },
                "required": ["patient_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_patient",
            "description": "Create or fetch existing patient by name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "doctor_id": {"type": "string", "description": "Doctor ID. Optional if doctor in memory."},
                    "full_name": {"type": "string"},
                    "dob": {"type": "string", "description": "YYYY-MM-DD"},
                    "phone": {"type": "string"},
                    "email": {"type": "string"}
                },
                "required": ["full_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_patient",
            "description": "Delete patient by ID. Call only after user explicit confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patient_id": {"type": "string"}
                },
                "required": ["patient_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_appointments",
            "description": "Get list of all scheduled appointments.",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_appointment",
            "description": "Get single appointment details by ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "appointment_id": {"type": "string"}
                },
                "required": ["appointment_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_appointment",
            "description": "Schedule an appointment for a patient with a doctor.",
            "parameters": {
                "type": "object",
                "properties": {
                    "doctor_id": {"type": "string", "description": "Doctor ID. Optional if doctor in memory."},
                    "patient_id": {"type": "string", "description": "Patient ID. Optional if patient in memory."},
                    "scheduled_at": {"type": "string", "description": "ISO 8601 string, e.g., 2026-08-01T10:00:00"},
                    "reason": {"type": "string"}
                },
                "required": ["scheduled_at"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_appointment",
            "description": "Delete appointment by ID. Call only after user explicit confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "appointment_id": {"type": "string"}
                },
                "required": ["appointment_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_prescription",
            "description": "Create a prescription for an appointment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "appointment_id": {"type": "string", "description": "Appointment ID. Optional if appointment in memory."},
                    "medication": {"type": "string"},
                    "dosage": {"type": "string"},
                    "notes": {"type": "string"}
                },
                "required": ["medication", "dosage"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_prescription",
            "description": "Delete prescription by ID. Call only after user explicit confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prescription_id": {"type": "string"}
                },
                "required": ["prescription_id"]
            }
        }
    }
]

os.makedirs(LOGS_DIR, exist_ok=True)


def log_trace(step: int, tool: str, status: str, http_status: int | None, details: object):
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "step": step,
        "tool": tool,
        "status": status,
        "http_status": http_status,
        "details": details
    }
    for trace_path in [CAPSTONE_TRACE_FILE, TRACE_FILE]:
        with open(trace_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


class MedicalCRMAgent:
    def __init__(self, email: str, password: str):
        self.email = email
        self.password = password
        self.token = None
        self.step_counter = 0

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]
        self.last_doctor = None
        self.last_patient = None
        self.last_appointment = None

    def _check_tool(self, tool_name: str):
        if tool_name not in ALLOWED_TOOLS:
            raise RuntimeError(f"[Guardrail Block] Tool '{tool_name}' is not in ALLOWED_TOOLS!")

    def login(self) -> bool:
        self._check_tool("login")
        try:
            res = requests.post(
                f"{API_BASE_URL}/api/auth/login",
                json={"email": self.email, "password": self.password},
                timeout=REQUEST_TIMEOUT
            )
            if res.status_code == 200:
                self.token = res.json().get("token")
                log_trace(0, "login", "SUCCESS", res.status_code, "Obtained JWT token")
                return True
            else:
                log_trace(0, "login", "FAILED", res.status_code, res.text)
                return False
        except Exception as e:
            log_trace(0, "login", "ERROR", 500, str(e))
            return False

    # --- DOCTORS ---

    def get_doctors(self) -> list[dict]:
        self._check_tool("get_doctors")
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.get(f"{API_BASE_URL}/api/doctors", headers=headers, timeout=REQUEST_TIMEOUT)
            data = res.json() if res.status_code == 200 else []
            log_trace(self.step_counter, "get_doctors", "SUCCESS" if res.status_code == 200 else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "get_doctors", "ERROR", 500, str(e))
            return []

    def create_doctor(self, full_name: str, specialty: str = "Терапевт", license_number: str = "") -> dict:
        self._check_tool("create_doctor")

        existing_doctors = self.get_doctors()
        matches = [
            doc for doc in existing_doctors
            if doc.get("fullName", "").strip().lower() == full_name.strip().lower()
        ]

        if len(matches) == 1:
            log_trace(self.step_counter, "create_doctor", "REUSED_EXACT_MATCH", 200, matches[0])
            self.last_doctor = matches[0]
            return matches[0]

        if len(matches) > 1:
            if license_number:
                for doc in matches:
                    if doc.get("licenseNumber") == license_number:
                        self.last_doctor = doc
                        return doc
            return {
                "ambiguity": True,
                "error": f"Знайдено кількох лікарів з ім'ям '{full_name}'. Будь ласка, уточніть номер ліцензії."
            }

        if not license_number:
            return {
                "missing_field": "license_number",
                "error": "Для створення нового лікаря потрібно вказати номер ліцензії."
            }

        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.post(
                f"{API_BASE_URL}/api/doctors",
                json={"fullName": full_name, "specialty": specialty, "licenseNumber": license_number},
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )
            data = res.json() if res.status_code in [200, 201] else {"error": res.text}
            if res.status_code in [200, 201]:
                self.last_doctor = data

            log_trace(self.step_counter, "create_doctor", "SUCCESS" if res.status_code in [200, 201] else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "create_doctor", "ERROR", 500, str(e))
            return {"error": str(e)}

    def delete_doctor(self, doctor_id: str) -> dict:
        self._check_tool("delete_doctor")
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.delete(f"{API_BASE_URL}/api/doctors/{doctor_id}", headers=headers, timeout=REQUEST_TIMEOUT)
            data = res.json() if res.status_code == 200 else {"error": res.text}
            log_trace(self.step_counter, "delete_doctor", "SUCCESS" if res.status_code == 200 else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "delete_doctor", "ERROR", 500, str(e))
            return {"error": str(e)}

    # --- PATIENTS ---

    def get_patients(self) -> list[dict]:
        self._check_tool("get_patients")
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.get(f"{API_BASE_URL}/api/patients", headers=headers, timeout=REQUEST_TIMEOUT)
            data = res.json() if res.status_code == 200 else []
            log_trace(self.step_counter, "get_patients", "SUCCESS" if res.status_code == 200 else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "get_patients", "ERROR", 500, str(e))
            return []

    def get_patient(self, patient_id: str) -> dict:
        self._check_tool("get_patient")
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.get(f"{API_BASE_URL}/api/patients/{patient_id}", headers=headers, timeout=REQUEST_TIMEOUT)
            data = res.json() if res.status_code == 200 else {"error": res.text}
            log_trace(self.step_counter, "get_patient", "SUCCESS" if res.status_code == 200 else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "get_patient", "ERROR", 500, str(e))
            return {"error": str(e)}

    def create_patient(self, doctor_id: str | None = None, full_name: str = "", dob: str = "", phone: str = "", email: str = "") -> dict:
        self._check_tool("create_patient")

        if not doctor_id and self.last_doctor:
            doctor_id = self.last_doctor.get("id")

        existing_patients = self.get_patients()
        matches = [
            pat for pat in existing_patients
            if pat.get("fullName", "").strip().lower() == full_name.strip().lower()
        ]

        if len(matches) == 1:
            log_trace(self.step_counter, "create_patient", "REUSED_EXACT_MATCH", 200, matches[0])
            self.last_patient = matches[0]
            return matches[0]

        if len(matches) > 1:
            if dob or phone or email:
                for pat in matches:
                    if (dob and pat.get("dob") == dob) or (email and pat.get("email") == email) or (phone and pat.get("phone") == phone):
                        self.last_patient = pat
                        return pat
            return {
                "ambiguity": True,
                "error": f"Знайдено кількох пацієнтів з ім'ям '{full_name}'. Будь ласка, уточніть дату народження або номер телефону."
            }

        if not doctor_id:
            return {"error": "Не вказано ID лікаря для прив'язки пацієнта."}

        ts = int(datetime.now().timestamp())
        if not dob:
            dob = "1990-01-01"
        if not phone:
            phone = f"+38000{ts % 10000000}"
        if not email:
            email = f"patient_{ts}@example.com"

        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.post(
                f"{API_BASE_URL}/api/patients",
                json={"doctorId": doctor_id, "fullName": full_name, "dob": dob, "phone": phone, "email": email},
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )
            data = res.json() if res.status_code in [200, 201] else {"error": res.text}
            if res.status_code in [200, 201]:
                self.last_patient = data

            log_trace(self.step_counter, "create_patient", "SUCCESS" if res.status_code in [200, 201] else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "create_patient", "ERROR", 500, str(e))
            return {"error": str(e)}

    def delete_patient(self, patient_id: str) -> dict:
        self._check_tool("delete_patient")
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.delete(f"{API_BASE_URL}/api/patients/{patient_id}", headers=headers, timeout=REQUEST_TIMEOUT)
            data = res.json() if res.status_code == 200 else {"error": res.text}
            log_trace(self.step_counter, "delete_patient", "SUCCESS" if res.status_code == 200 else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "delete_patient", "ERROR", 500, str(e))
            return {"error": str(e)}

    # --- APPOINTMENTS ---

    def get_appointments(self) -> list[dict]:
        self._check_tool("get_appointments")
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.get(f"{API_BASE_URL}/api/appointments", headers=headers, timeout=REQUEST_TIMEOUT)
            data = res.json() if res.status_code == 200 else []
            log_trace(self.step_counter, "get_appointments", "SUCCESS" if res.status_code == 200 else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "get_appointments", "ERROR", 500, str(e))
            return []

    def get_appointment(self, appointment_id: str) -> dict:
        self._check_tool("get_appointment")
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.get(f"{API_BASE_URL}/api/appointments/{appointment_id}", headers=headers, timeout=REQUEST_TIMEOUT)
            data = res.json() if res.status_code == 200 else {"error": res.text}
            log_trace(self.step_counter, "get_appointment", "SUCCESS" if res.status_code == 200 else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "get_appointment", "ERROR", 500, str(e))
            return {"error": str(e)}

    def create_appointment(self, doctor_id: str | None = None, patient_id: str | None = None, scheduled_at: str = "", reason: str = "Плановий огляд") -> dict:
        self._check_tool("create_appointment")

        if not doctor_id and self.last_doctor:
            doctor_id = self.last_doctor.get("id")
        if not patient_id and self.last_patient:
            patient_id = self.last_patient.get("id")

        if not doctor_id or not patient_id:
            return {"error": "Для створення прийому потрібні лікар та пацієнт."}

        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.post(
                f"{API_BASE_URL}/api/appointments",
                json={"doctorId": doctor_id, "patientId": patient_id, "scheduledAt": scheduled_at, "reason": reason},
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )
            data = res.json() if res.status_code in [200, 201] else {"error": res.text}
            if res.status_code in [200, 201]:
                self.last_appointment = data

            log_trace(self.step_counter, "create_appointment", "SUCCESS" if res.status_code in [200, 201] else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "create_appointment", "ERROR", 500, str(e))
            return {"error": str(e)}

    def delete_appointment(self, appointment_id: str) -> dict:
        self._check_tool("delete_appointment")
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.delete(f"{API_BASE_URL}/api/appointments/{appointment_id}", headers=headers, timeout=REQUEST_TIMEOUT)
            data = res.json() if res.status_code == 200 else {"error": res.text}
            log_trace(self.step_counter, "delete_appointment", "SUCCESS" if res.status_code == 200 else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "delete_appointment", "ERROR", 500, str(e))
            return {"error": str(e)}

    # --- PRESCRIPTIONS ---

    def create_prescription(self, appointment_id: str | None = None, medication: str = "", dosage: str = "", notes: str = "") -> dict:
        self._check_tool("create_prescription")

        if not appointment_id and self.last_appointment:
            appointment_id = self.last_appointment.get("id")

        if not appointment_id:
            return {"error": "appointment_id is required."}

        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.post(
                f"{API_BASE_URL}/api/prescriptions",
                json={"appointmentId": appointment_id, "medication": medication, "dosage": dosage, "notes": notes},
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )
            data = res.json() if res.status_code in [200, 201] else {"error": res.text}
            log_trace(self.step_counter, "create_prescription", "SUCCESS" if res.status_code in [200, 201] else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "create_prescription", "ERROR", 500, str(e))
            return {"error": str(e)}

    def delete_prescription(self, prescription_id: str) -> dict:
        self._check_tool("delete_prescription")
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.delete(f"{API_BASE_URL}/api/prescriptions/{prescription_id}", headers=headers, timeout=REQUEST_TIMEOUT)
            data = res.json() if res.status_code == 200 else {"error": res.text}
            log_trace(self.step_counter, "delete_prescription", "SUCCESS" if res.status_code == 200 else "FAILED", res.status_code, data)
            return data
        except Exception as e:
            log_trace(self.step_counter, "delete_prescription", "ERROR", 500, str(e))
            return {"error": str(e)}

    def execute_tool(self, tool_name: str, tool_args: dict) -> object:
        self.step_counter += 1

        if tool_name == "create_patient" and not tool_args.get("doctor_id") and self.last_doctor:
            tool_args["doctor_id"] = self.last_doctor.get("id")

        elif tool_name == "create_appointment":
            if not tool_args.get("doctor_id") and self.last_doctor:
                tool_args["doctor_id"] = self.last_doctor.get("id")
            if not tool_args.get("patient_id") and self.last_patient:
                tool_args["patient_id"] = self.last_patient.get("id")

        elif tool_name == "create_prescription" and not tool_args.get("appointment_id") and self.last_appointment:
            tool_args["appointment_id"] = self.last_appointment.get("id")

        method = getattr(self, tool_name, None)
        if not method or not callable(method):
            return {"error": f"Tool '{tool_name}' not implemented"}
        try:
            return method(**tool_args)
        except Exception as e:
            return {"error": str(e)}

    def chat(self, user_message: str) -> str:
        if not self.token:
            if not self.login():
                return "Помилка авторизації в CRM API."

        # 1. Якщо це перший запуск — ініціалізуємо системне повідомлення
        if not self.messages:
            self.messages.append({
                "role": "system",
                "content": SYSTEM_PROMPT
            })

        # 2. Додаємо нове повідомлення користувача до ІСНУЮЧОЇ історії
        self.messages.append({
            "role": "user",
            "content": user_message
        })

        turns = 0
        while turns < MAX_STEPS:
            turns += 1

            response = client.chat.completions.create(
                model=MODEL,
                temperature=0.0,
                max_completion_tokens=1024,
                messages=self.messages,
                tools=TOOLS,
                tool_choice="auto"
            )

            response_message = response.choices[0].message

            assistant_message: dict = {
                "role": "assistant",
                "content": response_message.content or ""
            }

            if response_message.tool_calls:
                assistant_message["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in response_message.tool_calls
                ]

            self.messages.append(assistant_message)

            if response_message.tool_calls:
                for tool_call in response_message.tool_calls:
                    fn_name = tool_call.function.name
                    fn_args = json.loads(tool_call.function.arguments or "{}")

                    print(f"[ReAct Step {self.step_counter}] Executing tool: {fn_name}({fn_args})")
                    tool_result_dict = self.execute_tool(fn_name, fn_args)

                    tool_message = {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(tool_result_dict, ensure_ascii=False)
                    }
                    self.messages.append(tool_message)
            else:
                return response_message.content or ""

        return "Перевищено ліміт кроків ReAct агента."

global_agent = MedicalCRMAgent(
    os.getenv("ADMIN_EMAIL", "admin@healthflow.com"),
    os.getenv("ADMIN_PASSWORD", "admin123")
)


class AgentHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            file_path = os.path.join(FRONTEND_DIR, "index.html")
            content_type = "text/html"
        elif self.path == "/style.css":
            file_path = os.path.join(FRONTEND_DIR, "style.css")
            content_type = "text/css"
        elif self.path == "/script.js":
            file_path = os.path.join(FRONTEND_DIR, "script.js")
            content_type = "application/javascript"
        else:
            self.send_response(404)
            self.end_headers()
            return

        try:
            with open(file_path, "rb") as f:
                self.send_response(200)
                self.send_header("Content-type", content_type)
                self.end_headers()
                self.wfile.write(f.read())
        except FileNotFoundError:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/agent/chat":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)

            try:
                body = json.loads(post_data.decode('utf-8'))
                user_msg = body.get("message", "")

                if not user_msg:
                    self._send_json({"error": "Message is required"}, 400)
                    return

                agent_response = global_agent.chat(user_msg)
                self._send_json({"response": agent_response}, 200)
            except Exception as e:
                self._send_json({"error": str(e)}, 500)
        else:
            self._send_json({"error": "Not Found"}, 404)

    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))


def run_http_server(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, AgentHTTPRequestHandler)
    print(f"HTTP Сервер Агента запущено на http://localhost:{port}")
    print(f"Веб-інтерфейс: http://localhost:{port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер зупинено.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--server":
        run_http_server(port=8000)
    else:
        print("AI Medical Agent готовий! (Введіть 'exit' для виходу)\n")
        while True:
            try:
                prompt = input("\nТи: ")
                if prompt.strip().lower() in ["exit", "quit", "вихід"]:
                    break
                if not prompt.strip():
                    continue

                response = global_agent.chat(prompt)
                print(f"\nАгент: {response}")
            except (KeyboardInterrupt, EOFError):
                break
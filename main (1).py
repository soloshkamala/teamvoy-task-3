#!/usr/bin/env python3
"""Week 3 agent demo — mock tools (L1) or API tools (--use-api)."""

from __future__ import annotations

import argparse
import json
import os
import sys

from dotenv import load_dotenv

load_dotenv()

# Guardrails & tracing
from guardrails import GuardrailError, assert_tool_allowed, max_steps_instruction
from tracing import log_step, reset_log

_step_counter = 0


def _reset_steps() -> None:
  """Reset the per-run tool-call budget (called before each command)."""
  global _step_counter
  _step_counter = 0


def _wrap_tool(name: str, fn):
  """Wrap tool handler with allowlist check and trace logging."""

  def inner(**kwargs):
    global _step_counter
    assert_tool_allowed(name)
    _step_counter += 1
    if _step_counter > int(os.getenv("MAX_AGENT_STEPS", "12")):
      raise GuardrailError("Max agent steps exceeded")
    try:
      result = fn(**kwargs)
      log_step(_step_counter, name, kwargs, result)
      return json.dumps(result, ensure_ascii=False) if not isinstance(result, str) else result
    except Exception as e:
      log_step(_step_counter, name, kwargs, None, error=str(e))
      raise

  inner.__name__ = name
  return inner


def build_agent(use_api: bool):
  try:
    from agents import Agent, function_tool
  except ImportError:
    print("Install dependencies: pip install -r requirements.txt", file=sys.stderr)
    sys.exit(1)

  if use_api:
    from tools.api_crm import (
      api_create_activity,
      api_create_company,
      api_create_contact,
      api_create_deal,
      api_get_activities,
      api_get_company_activities,
      api_get_contacts,
      api_get_deals,
      api_list_companies,
      api_search_companies,
    )

    @function_tool
    def search_companies(query: str) -> str:
      """Search companies by name or domain."""
      return _wrap_tool("api_search_companies", api_search_companies)(query=query)

    @function_tool
    def list_companies() -> str:
      """List all companies in the CRM. Use when the user asks for every company or a full company list (no search filter)."""
      return _wrap_tool("api_list_companies", api_list_companies)()

    @function_tool
    def get_deals(company_id: int) -> str:
      """Get active deals for a company."""
      return _wrap_tool("api_get_deals", api_get_deals)(company_id=company_id, active_only=True)

    @function_tool
    def get_contacts(company_id: int) -> str:
      """List all contacts for a company."""
      return _wrap_tool("api_get_contacts", api_get_contacts)(company_id=company_id)

    @function_tool
    def get_activities(deal_id: int) -> str:
      """List all activities for a specific deal (угода)."""
      return _wrap_tool("api_get_activities", api_get_activities)(deal_id=deal_id)

    @function_tool
    def get_company_activities(company_id: int) -> str:
      """List all activities for a company across every deal belonging to that company."""
      return _wrap_tool("api_get_company_activities", api_get_company_activities)(company_id=company_id)

    @function_tool
    def create_company(name: str, domain: str = "") -> str:
      """Create a new company in the CRM. Returns the created company with its id."""
      return _wrap_tool("api_create_company", api_create_company)(name=name, domain=domain or None)

    @function_tool
    def create_contact(company_id: int, name: str, email: str, role: str = "") -> str:
      """Create a contact under a company. Returns the created contact with its id."""
      return _wrap_tool("api_create_contact", api_create_contact)(
        company_id=company_id, name=name, email=email, role=role or None
      )

    @function_tool
    def create_deal(company_id: int, title: str, stage: str = "active", amount: int = 0) -> str:
      """Create a deal under a company. Returns the created deal with its id."""
      return _wrap_tool("api_create_deal", api_create_deal)(
        company_id=company_id, title=title, stage=stage, amount=amount
      )

    @function_tool
    def create_activity(deal_id: int, activity_type: str, note: str) -> str:
      """Create a CRM activity on a deal."""
      return _wrap_tool("api_create_activity", api_create_activity)(
        deal_id=deal_id, activity_type=activity_type, note=note
      )

    tools = [
      search_companies,
      list_companies,
      get_deals,
      get_contacts,
      get_activities,
      get_company_activities,
      create_company,
      create_contact,
      create_deal,
      create_activity,
    ]
    instructions = (
      "You are a CRM assistant that can build and operate a CRM. "
      "Use tools to search or list companies, read deals, contacts and activities, "
      "and CREATE companies, contacts, deals and activities. "
      "When the user asks for all companies, use list_companies. "
      "Use get_activities for one deal; use get_company_activities for every activity under a company. "
      "When onboarding a client, create the company first, then use the returned id for contacts and deals, "
      "then create activities on those deals. "
      + max_steps_instruction()
    )
  else:
    from tools.mock_crm import get_deals as mock_get_deals
    from tools.mock_crm import search_companies as mock_search

    @function_tool
    def search_companies(query: str) -> str:
      """Search companies by name or domain."""
      return _wrap_tool("search_companies", mock_search)(query=query)

    @function_tool
    def get_deals(company_id: int) -> str:
      """Get active deals for a company."""
      return _wrap_tool("get_deals", mock_get_deals)(company_id=company_id, active_only=True)

    @function_tool
    def draft_follow_up(company_name: str, deals_summary: str) -> str:
      """Draft a short follow-up email based on deal context."""
      body = (
        f"Subject: Follow-up — {company_name}\n\n"
        f"Hi,\n\nFollowing up on our opportunities:\n{deals_summary}\n\nBest regards"
      )
      return _wrap_tool("draft_follow_up", lambda **_: body)(company_name=company_name, deals_summary=deals_summary)

    tools = [search_companies, get_deals, draft_follow_up]
    instructions = (
      "You are a CRM assistant. Search companies, fetch deals, then draft a follow-up. "
      + max_steps_instruction()
    )

  return Agent(name="CRM Agent", instructions=instructions, tools=tools)


EXIT_WORDS = {"exit", "quit", "q", ":q", "вихід", "вийти"}


def run_once(agent, prompt: str, conversation: list | None):
  """Run a single command. Returns (final_output, next_conversation)."""
  from agents import Runner

  _reset_steps()
  # Keep short-term memory: feed prior turns back in so the agent remembers
  # e.g. the company id it just created.
  agent_input = (conversation + [{"role": "user", "content": prompt}]) if conversation else prompt
  result = Runner.run_sync(agent, agent_input)
  return result.final_output, result.to_input_list()


def chat_loop(agent, mode: str) -> None:
  """Interactive REPL: launch once, then type commands in one session."""
  print(f"CRM agent ready ({mode} mode). Type a command, or 'exit' to quit.\n")
  conversation: list | None = None
  while True:
    try:
      prompt = input("crm> ").strip()
    except (EOFError, KeyboardInterrupt):
      print("\nBye.")
      return
    if not prompt:
      continue
    if prompt.lower() in EXIT_WORDS:
      print("Bye.")
      return
    try:
      answer, conversation = run_once(agent, prompt, conversation)
      print(f"\n{answer}\n")
      print(f"(trace → logs/trace.jsonl, {_step_counter} tool calls this turn)\n")
    except GuardrailError as e:
      print(f"\n[guardrail] {e}\n")
    except Exception as e:  # keep the session alive on tool/API errors
      print(f"\n[error] {e}\n")


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("prompt", nargs="?", default="Знайди Acme Corp і підготуй follow-up по активних deals")
  parser.add_argument("--use-api", action="store_true", help="Use Mini CRM HTTP API instead of mock data")
  parser.add_argument("--chat", action="store_true", help="Interactive REPL: keep one session and type commands")
  args = parser.parse_args()

  if not os.getenv("OPENAI_API_KEY"):
    print("Set OPENAI_API_KEY in .env", file=sys.stderr)
    sys.exit(1)

  reset_log()
  agent = build_agent(use_api=args.use_api)
  mode = "API" if args.use_api else "mock"

  if args.chat:
    chat_loop(agent, mode)
    return

  print(f"Running agent ({mode} mode)...\n")
  answer, _ = run_once(agent, args.prompt, None)
  print("\n--- Final answer ---\n")
  print(answer)
  print(f"\nTrace written to logs/trace.jsonl ({_step_counter} tool calls)")


if __name__ == "__main__":
  main()

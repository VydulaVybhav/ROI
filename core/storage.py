import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

_client: Client | None = None


def _get_client() -> Client:
    global _client
    if _client is None:
        _client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])
    return _client


def _db(table: str):
    return _get_client().table(table)


# ─── Ideas (solo) ─────────────────────────────────────────────────────────────

def load_ideas() -> list:
    return _db("mia_ideas").select("*").order("submitted_at", desc=True).execute().data or []


def save_idea(idea: dict) -> None:
    payload = {k: v for k, v in idea.items() if k not in ("submitted_at", "updated_at")}
    _db("mia_ideas").insert(payload).execute()


def update_idea(idea_id: str, updates: dict) -> None:
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    _db("mia_ideas").update(updates).eq("id", idea_id).execute()


# ─── Rooms ────────────────────────────────────────────────────────────────────

def load_rooms() -> list:
    return _db("mia_rooms").select("*").order("created_at", desc=True).execute().data or []


def create_room(code: str, host_id: str, idea_name: str, idea_description: str) -> dict:
    payload = {
        "code": code,
        "host_id": host_id,
        "idea_name": idea_name,
        "idea_description": idea_description,
        "status": "waiting",
        "phase": "waiting",
        "current_question": 0,
        "group_questions": [],
        "final_submitted": False,
    }
    return _db("mia_rooms").insert(payload).execute().data[0]


def get_room(code: str) -> dict | None:
    res = _db("mia_rooms").select("*").eq("code", code).execute()
    return res.data[0] if res.data else None


def update_room(code: str, updates: dict) -> None:
    _db("mia_rooms").update(updates).eq("code", code).execute()


# ─── Participants ──────────────────────────────────────────────────────────────

def join_room(room_code: str, participant_id: str, name: str, is_host: bool = False) -> dict:
    payload = {"id": participant_id, "room_code": room_code, "name": name, "is_host": is_host}
    return _db("mia_participants").upsert(payload).execute().data[0]


def get_participants(room_code: str) -> list:
    return _db("mia_participants").select("*").eq("room_code", room_code).order("joined_at").execute().data or []


# ─── Responses (group phase) ──────────────────────────────────────────────────

def save_response(room_code: str, participant_id: str, question_key: str, response_value) -> None:
    payload = {
        "room_code": room_code,
        "participant_id": participant_id,
        "question_key": question_key,
        "response": str(response_value),
    }
    _db("mia_responses").upsert(payload, on_conflict="room_code,participant_id,question_key").execute()


def get_responses_for_question(room_code: str, question_key: str) -> list:
    return _db("mia_responses").select("*").eq("room_code", room_code).eq("question_key", question_key).execute().data or []


def get_all_responses(room_code: str) -> list:
    return _db("mia_responses").select("*, mia_participants(name)").eq("room_code", room_code).order("submitted_at").execute().data or []


# ─── Solo responses ───────────────────────────────────────────────────────────

def get_solo_response(room_code: str, participant_id: str) -> dict | None:
    res = _db("mia_solo_responses").select("*").eq("room_code", room_code).eq("participant_id", participant_id).execute()
    return res.data[0] if res.data else None


def save_solo_response(room_code: str, participant_id: str, data: dict) -> None:
    payload = {"room_code": room_code, "participant_id": participant_id, **data}
    _db("mia_solo_responses").upsert(payload, on_conflict="room_code,participant_id").execute()


def get_all_solo_responses(room_code: str) -> list:
    return _db("mia_solo_responses").select("*, mia_participants(name)").eq("room_code", room_code).execute().data or []


# ─── Scrutiny ─────────────────────────────────────────────────────────────────

def get_scrutiny(room_code: str, scrutinizer_id: str) -> dict | None:
    res = _db("mia_scrutiny").select("*").eq("room_code", room_code).eq("scrutinizer_id", scrutinizer_id).execute()
    return res.data[0] if res.data else None


def save_scrutiny(room_code: str, scrutinizer_id: str, target_id: str, answers: dict, complete: bool = False) -> None:
    payload = {
        "room_code": room_code,
        "scrutinizer_id": scrutinizer_id,
        "target_id": target_id,
        "answers": answers,
        "complete": complete,
    }
    _db("mia_scrutiny").upsert(payload, on_conflict="room_code,scrutinizer_id").execute()


def get_all_scrutiny(room_code: str) -> list:
    return _db("mia_scrutiny").select("*").eq("room_code", room_code).execute().data or []


# ─── Acceptances (final phase) ────────────────────────────────────────────────

def save_acceptance(room_code: str, participant_id: str, accepted: bool) -> None:
    payload = {"room_code": room_code, "participant_id": participant_id, "accepted": accepted}
    _db("mia_acceptances").upsert(payload, on_conflict="room_code,participant_id").execute()


def get_acceptances(room_code: str) -> list:
    return _db("mia_acceptances").select("*, mia_participants(name)").eq("room_code", room_code).execute().data or []

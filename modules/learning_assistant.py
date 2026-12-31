"""GrowWise AI learning coach integration and assessment persistence."""
import os
import requests
import streamlit as st
from dotenv import load_dotenv
from database.db import get_connection

load_dotenv()
def _read_api_config():
    # Local development uses .env; Streamlit Cloud uses app Secrets.
    load_dotenv(override=True)
    api_url = os.getenv("GROWWISE_AI_API_URL", "").strip()
    api_key = os.getenv("GROWWISE_AI_API_KEY", "").strip()
    try:
        api_url = api_url or str(st.secrets.get("GROWWISE_AI_API_URL", "")).strip()
        api_key = api_key or str(st.secrets.get("GROWWISE_AI_API_KEY", "")).strip()
    except Exception:
        pass
    return api_url.rstrip("/"), api_key


def prepare_employee_context(data):
    profile = data.get("profile") or {}
    lines = [
        f"Employee: {profile.get('full_name', 'Unknown')}",
        f"Job role: {profile.get('role_name', 'Not assigned')}",
        f"Department: {profile.get('department_name', 'Not assigned')}",
        "\nCURRENT RECORDED SKILLS:"
    ]
    skills = data.get("skills", [])
    if skills:
        lines.extend(f"- {s['skill_name']}: Level {s['proficiency_level']}/5" for s in skills)
    else:
        lines.append("- No skills have been recorded yet. Do not assume a level.")
    lines.append("\nSKILL GAPS:")
    gaps = data.get("skill_gaps", [])
    if gaps:
        lines.extend(
            f"- {g['skill_name']}: current {g['current_level']}/5, required {g['required_level']}/5, gap {g['skill_gap']}"
            for g in gaps
        )
    else:
        lines.append("- No role-based skill gaps are currently recorded.")
    lines.append("\nCOURSES:")
    lines.extend(
        f"- {c['course_title']}: {c.get('progress', 0)}% complete; status {c.get('status', 'Unknown')}"
        for c in data.get("courses", [])
    )
    lines.append("\nAVAILABLE RECOMMENDED COURSES:")
    lines.extend(
        f"- {c['course_title']} (skill: {c.get('skill_name', 'General')}, level: {c.get('difficulty_level', 'Unknown')}, duration: {c.get('duration_hours', 0)} hours)"
        for c in data.get("recommendations", [])
    )
    lines.append("\nPAST ASSESSMENTS:")
    lines.extend(
        f"- {a['assessment_name']}: {a['score']}% for {a.get('skill_name') or 'General'}"
        for a in data.get("assessments", [])
    )
    return "\n".join(lines)


MODE_INSTRUCTIONS = {
    "coach": "Act as a personalized workplace learning coach. Identify the most important development priorities from the employee data. Give a practical, achievable learning plan with weekly milestones, practice tasks, and measurable outcomes. Recommend existing courses by their exact titles when relevant. Never invent courses or claim an unrecorded skill level.",
    "tutor": "Act as a patient, practical learning tutor. Explain the requested topic in clear steps, use a workplace-relevant example, then give a short practice exercise and explain how the learner can check their answer. Adapt the explanation to the employee's recorded skill level only when available.",
}


def generate_learning_response(question, employee_data, history=None, mode="coach"):
    api_url, api_key = _read_api_config()
    if not api_url or not api_key:
        return "The AI service is not configured yet. Add GROWWISE_AI_API_URL and GROWWISE_AI_API_KEY to Streamlit Cloud Secrets (or your local .env file)."
    context = prepare_employee_context(employee_data)
    instruction = MODE_INSTRUCTIONS.get(mode, MODE_INSTRUCTIONS["coach"])
    prompt = f"{instruction}\n\nEmployee request: {question}"
    if history:
        prompt += "\n\nRecent conversation:\n" + "\n".join(
            f"{m.get('role', 'user').capitalize()}: {m.get('content', '')}" for m in history[-8:]
        )
    try:
        response = requests.post(
            f"{api_url}/chat",
            headers={"X-API-Key": api_key},
            json={"question": prompt, "context": context},
            timeout=200,
        )
        response.raise_for_status()
        return response.json().get("response", "I couldn't generate a response. Please try again.")
    except requests.exceptions.Timeout:
        return "The AI is taking longer than expected. Please try again."
    except requests.exceptions.ConnectionError:
        return "I couldn't connect to the AI service. Please check whether the AI API runtime is running."
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        if status == 404:
            return (
                "The AI endpoint was not found (HTTP 404). Your Colab ngrok URL in the .env file "
                "is probably old. Re-run the final API server cell in Colab, copy the NEW API URL "
                "printed there into GROWWISE_AI_API_URL (without adding /chat), copy the matching "
                "API KEY into GROWWISE_AI_API_KEY, save .env, then rerun Streamlit."
            )
        if status == 401:
            return "The AI API rejected the key (HTTP 401). Copy the current API KEY printed by the running Colab notebook into GROWWISE_AI_API_KEY in .env."
        return f"The AI service returned HTTP {status}. Please check the running Colab API."

    except (requests.exceptions.RequestException, ValueError):
        return "Something went wrong while contacting GrowWise AI. Please try again."


def save_assessment_result(user_id, skill_name, score):
    """Persist quiz score. Skill level is deliberately not auto-overwritten; HR can review it."""
    connection = get_connection()
    try:
        skill = connection.execute(
            "SELECT skill_id FROM skills WHERE LOWER(skill_name) = LOWER(?)", (skill_name,)
        ).fetchone()
        if not skill:
            inserted_skill = connection.execute(
                "INSERT INTO skills (skill_name, skill_category) VALUES (?, ?) RETURNING skill_id",
                (skill_name, "Technical")
            ).fetchone()
            skill_id = inserted_skill["skill_id"]
        else:
            skill_id = skill["skill_id"]
        assessment_name = f"GrowWise AI {skill_name} Skill Assessment"
        assessment = connection.execute(
            "SELECT assessment_id FROM assessments WHERE assessment_name = ? AND skill_id = ?",
            (assessment_name, skill_id),
        ).fetchone()
        if assessment:
            assessment_id = assessment["assessment_id"]
        else:
            inserted_assessment = connection.execute(
                "INSERT INTO assessments (assessment_name, skill_id, description) VALUES (?, ?, ?) RETURNING assessment_id",
                (assessment_name, skill_id, "AI Learning Assistant multiple-choice skill check"),
            ).fetchone()
            assessment_id = inserted_assessment["assessment_id"]
        connection.execute(
            "INSERT INTO assessment_results (user_id, assessment_id, score) VALUES (?, ?, ?)",
            (user_id, assessment_id, float(score)),
        )
        connection.commit()
    finally:
        connection.close()

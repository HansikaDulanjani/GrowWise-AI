import streamlit as st

from modules.authentication import require_auth
from modules.employee_dashboard import get_employee_dashboard_data
from modules.local_learning_engine import (
    create_learning_plan,
    generate_tutor_lesson,
    get_assessment_questions,
    save_assessment_result,
)

st.html('<div class="home-page-marker"></div>')
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg,#F3F6F0 0%,#E8F0E7 55%,#F7F8F3 100%) !important;
}
[data-testid="stMain"] h1,
[data-testid="stMain"] h2,
[data-testid="stMain"] h3,
[data-testid="stMain"] h4,
[data-testid="stMain"] p,
[data-testid="stMain"] li,
[data-testid="stMain"] label,
[data-testid="stMain"] span,
[data-testid="stMain"] strong,
[data-testid="stMain"] small {
    color: #344F40 !important;
    -webkit-text-fill-color: #344F40 !important;
}
[data-testid="stMain"] input,
[data-testid="stMain"] textarea,
[data-testid="stMain"] [data-baseweb="select"] *,
[data-testid="stMain"] [data-baseweb="input"] input {
    background-color: #FFFFFF !important;
    color: #344F40 !important;
    -webkit-text-fill-color: #344F40 !important;
    caret-color: #344F40 !important;
}
[data-testid="stMain"] input::placeholder,
[data-testid="stMain"] textarea::placeholder {
    color: #78877C !important;
    -webkit-text-fill-color: #78877C !important;
    opacity: 1 !important;
}
[data-testid="stMain"] .stButton button,
[data-testid="stMain"] .stFormSubmitButton button {
    background: #DCEBDD !important;
    color: #344F40 !important;
    border: 1px solid #C9DEC9 !important;
    border-radius: 10px !important;
}
[data-testid="stMain"] .stButton button p,
[data-testid="stMain"] .stFormSubmitButton button p {
    color: #344F40 !important;
    -webkit-text-fill-color: #344F40 !important;
}
[data-testid="stMain"] [data-testid="stAlert"] p,
[data-testid="stMain"] [data-testid="stAlert"] span {
    color: #344F40 !important;
    -webkit-text-fill-color: #344F40 !important;
}
.course-card {
    background: #FFFFFF;
    border: 1px solid #D4E3D4;
    border-radius: 13px;
    padding: 15px 17px;
    margin: 8px 0 12px;
}
.course-card h4 {
    color: #344F40 !important;
    margin: 0 0 7px 0;
}
.course-card p {
    color: #587A67 !important;
    margin: 5px 0;
}
.plan-day {
    background: #FFFFFF;
    border: 1px solid #D4E3D4;
    border-left: 4px solid #8FBE9E;
    border-radius: 11px;
    padding: 13px 16px;
    margin: 8px 0;
}
.plan-day h4 {
    color: #344F40 !important;
    margin: 0 0 6px 0;
}
</style>
""", unsafe_allow_html=True)

user = require_auth(allowed_roles=["employee"])
employee_data = get_employee_dashboard_data(user["user_id"])
if not employee_data:
    st.error("Unable to load your employee information.")
    st.stop()

profile = employee_data["profile"]
st.markdown("""
<div style="background:linear-gradient(120deg,#DCEBDD,#F7F8F3);border:1px solid #C9DEC9;border-radius:18px;padding:24px;margin-bottom:18px">
<h1 style="color:#344F40;margin:0">🌱 Your Personal Learning Coach</h1>
<p style="color:#587A67;margin:8px 0 0">Assess your knowledge, build a practical learning plan and get guidance to develop your workplace skills.</p>
</div>
""", unsafe_allow_html=True)

coach_tab, assessment_tab, tutor_tab = st.tabs(
    ["✨ Learning Coach", "📝 Skill Assessment", "📚 Learning Tutor"]
)

with coach_tab:
    st.subheader("Create your personal learning plan")
    st.caption("Your roadmap is based on your job role, recorded skills, skill gaps and available learning opportunities.")
    with st.form("local_learning_plan_form"):
        goal = st.text_area(
            "What would you like to achieve?",
            placeholder="e.g. Improve my Power BI skills and become confident in data analysis."
        )
        duration = st.selectbox(
            "Plan duration", [7, 14, 30],
            format_func=lambda value: f"{value} days"
        )
        intensity = st.selectbox(
            "Learning intensity",
            [("Light", 20), ("Balanced", 40), ("Focused", 60)],
            format_func=lambda item: f"{item[0]} – {item[1]} minutes per day"
        )
        submitted = st.form_submit_button(
            "Create my learning plan", use_container_width=True
        )

    if submitted:
        try:
            st.session_state["gw_local_plan"] = create_learning_plan(
                employee_data, goal, duration, intensity[1]
            )
        except ValueError as exc:
            st.warning(str(exc))

    if st.session_state.get("gw_local_plan"):
        st.markdown("## Your learning plan")
        st.markdown(st.session_state["gw_local_plan"])

        st.markdown("## Relevant courses available to you")
        recommended = employee_data.get("recommendations") or []
        enrolled = employee_data.get("courses") or []
        # Prefer recommended courses, but still show enrolled courses if no
        # unstarted recommendations exist for this employee.
        course_list = recommended if recommended else enrolled
        if course_list:
            if recommended:
                st.caption("These courses are matched to your recorded skill gaps.")
            else:
                st.caption("No additional recommendations are available, so your current enrolled courses are shown.")
            for course in course_list:
                title = course.get("course_title") or "Untitled course"
                skill = course.get("skill_name") or "General skill"
                description = course.get("description") or "Build practical knowledge through this learning opportunity."
                level = course.get("difficulty_level") or "Level not specified"
                duration_hours = float(course.get("duration_hours") or 0)
                with st.container(border=True):
                    st.markdown(f"### {title}")
                    st.markdown(f"**Skill:** {skill}")
                    st.write(description)
                    st.caption(f"{level} · {duration_hours:g} hours")
                    if course.get("resource_url"):
                        st.link_button(
                            "Open course ↗",
                            course["resource_url"],
                            use_container_width=False
                        )
        else:
            st.info(
                "There are no matching courses in the course catalogue yet. "
                "Your daily roadmap is still available; ask HR to add courses for your priority skills."
            )

with assessment_tab:
    st.subheader("Check your current knowledge")
    st.info(
        "Choose a skill and answer five questions. Your score is saved to My Progress. "
        "It is a learning indicator, not a certified proficiency rating; HR should review it "
        "before changing your official skill level."
    )
    skill_names = [item["skill_name"] for item in employee_data.get("skills", [])]
    gap_names = [item["skill_name"] for item in employee_data.get("skill_gaps", [])]
    recommendation_names = [
        item.get("skill_name") for item in employee_data.get("recommendations", [])
        if item.get("skill_name")
    ]
    options = list(dict.fromkeys(
        skill_names + gap_names + recommendation_names +
        ["Python", "SQL", "Power BI", "Communication"]
    ))
    selected_skill = st.selectbox("Select a skill", options)
    if st.button("Start / restart assessment"):
        st.session_state["gw_assessment_skill"] = selected_skill
        st.session_state["gw_assessment_questions"] = get_assessment_questions(selected_skill)
        st.session_state.pop("gw_assessment_result", None)

    if (
        st.session_state.get("gw_assessment_skill") == selected_skill
        and st.session_state.get("gw_assessment_questions")
    ):
        questions = st.session_state["gw_assessment_questions"]
        with st.form("gw_assessment_answers"):
            answers = []
            for index, (question, choices, correct_index, explanation) in enumerate(questions):
                st.markdown(f"**{index + 1}. {question}**")
                answers.append(st.radio(
                    "Choose one answer",
                    choices,
                    key=f"gw_answer_{index}",
                    index=None,
                    label_visibility="collapsed"
                ))
            assessment_submitted = st.form_submit_button(
                "Submit assessment", use_container_width=True
            )
        if assessment_submitted:
            correct_count = sum(
                1 for answer, item in zip(answers, questions)
                if answer == item[1][item[2]]
            )
            score = round(correct_count / len(questions) * 100, 1)
            try:
                save_assessment_result(user["user_id"], selected_skill, score)
                st.session_state["gw_assessment_result"] = {
                    "score": score, "correct": correct_count,
                    "questions": questions, "answers": answers
                }
            except Exception as exc:
                st.error(f"Could not save the assessment result: {exc}")

    result = st.session_state.get("gw_assessment_result")
    if result:
        st.markdown(f"### Latest {selected_skill} result")
        st.metric("Score", f"{result['score']:.1f}%", f"{result['correct']} out of 5 correct")
        if result["score"] >= 80:
            st.success("Strong result. Keep practising to maintain and deepen your knowledge.")
        elif result["score"] >= 60:
            st.info("Good foundation. Review the explanations and practise the topics you missed.")
        else:
            st.warning("This is a useful starting point. Review the basics and try again after practice.")
        with st.expander("Review answers and explanations"):
            for index, (item, answer) in enumerate(zip(result["questions"], result["answers"])):
                st.markdown(f"**{index + 1}. {item[0]}**")
                st.write(f"Your answer: {answer or 'Not answered'}")
                st.write(f"Correct answer: {item[1][item[2]]}")
                st.caption(item[3])
        st.caption("Your score is saved under My Progress / assessment results. It does not automatically change your official skill level.")

with tutor_tab:
    st.subheader("Learn with your learning tutor")
    st.caption("Get a clear explanation, a practical example and an exercise.")
    with st.form("local_tutor_form"):
        topic = st.text_input(
            "What topic would you like to learn?",
            placeholder="e.g. SQL joins, Python functions, Power BI DAX"
        )
        style = st.selectbox("Explanation style", ["Beginner-friendly", "More detailed"])
        teach = st.form_submit_button("Teach me", use_container_width=True)
    if teach:
        try:
            st.session_state["gw_tutor_lesson"] = generate_tutor_lesson(topic, style)
        except ValueError as exc:
            st.warning(str(exc))
    if st.session_state.get("gw_tutor_lesson"):
        st.markdown("### Your lesson")
        st.markdown(st.session_state["gw_tutor_lesson"])

st.divider()
st.caption("🌱 GrowWise AI · Learn with purpose. Grow with confidence.")

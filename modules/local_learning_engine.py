"""
Local GrowWise learning engine.
No Colab, ngrok, API key, external AI service or additional package required.
Uses employee data from the existing SQLite database and curated learning guidance.
"""
import random
from database.db import get_connection

# Question bank: questions are fixed and scored locally.
QUESTION_BANK = {
    "python": [
        ("Which keyword defines a function in Python?", ["func", "def", "function", "define"], 1, "Python uses the def keyword to define a function."),
        ("What is the result of len([2, 4, 6])?", ["2", "3", "6", "Error"], 1, "The list contains three items, so len() returns 3."),
        ("Which data type stores key-value pairs?", ["list", "tuple", "dictionary", "set"], 2, "A dictionary stores values using unique keys."),
        ("What does a for loop commonly do?", ["Repeats code over an iterable", "Defines a class", "Stops a program", "Imports a library"], 0, "A for loop iterates over items in a sequence or other iterable."),
        ("Which library is widely used for tabular data analysis?", ["Pandas", "Turtle", "Pygame", "Tkinter"], 0, "Pandas provides DataFrame tools for tabular data.")
    ],
    "sql": [
        ("Which SQL statement retrieves data?", ["GET", "OPEN", "SELECT", "FETCH ALL"], 2, "SELECT retrieves rows from one or more tables."),
        ("Which clause filters rows?", ["ORDER BY", "WHERE", "GROUP BY", "JOIN"], 1, "WHERE filters rows based on a condition."),
        ("Which function counts rows?", ["SUM()", "TOTAL()", "COUNT()", "NUMBER()"], 2, "COUNT() returns the number of rows or non-NULL values."),
        ("Which join returns matching rows from both tables?", ["INNER JOIN", "LEFT JOIN", "CROSS JOIN", "FULL TEXT"], 0, "INNER JOIN returns rows where the join condition matches."),
        ("Which clause sorts query results?", ["SORT", "ARRANGE", "ORDER BY", "GROUP BY"], 2, "ORDER BY sorts the result set.")
    ],
    "power bi": [
        ("What is DAX mainly used for in Power BI?", ["Designing images", "Calculations and measures", "Writing HTML", "Managing network devices"], 1, "DAX is the expression language used for measures and calculated columns."),
        ("What does a slicer do?", ["Filters report visuals", "Deletes a table", "Creates a database", "Publishes a website"], 0, "A slicer is an interactive visual filter."),
        ("Which view is used to manage table relationships?", ["Report view", "Model view", "Reading view", "Mobile view"], 1, "Model view shows tables and their relationships."),
        ("What is a measure?", ["A dynamic calculation", "A picture", "A data source", "A page title"], 0, "Measures calculate results in the current filter context."),
        ("What is Power Query used for?", ["Transforming and preparing data", "Creating passwords", "Building websites", "Writing Java programs"], 0, "Power Query is used to connect, clean and transform data.")
    ],
    "communication": [
        ("What is active listening?", ["Planning your reply while others speak", "Giving full attention and clarifying", "Interrupting often", "Avoiding questions"], 1, "Active listening means paying attention, clarifying and confirming understanding."),
        ("Which is the clearest workplace update?", ["Done", "I think maybe...", "The task is complete; I tested the main flow.", "Whatever"], 2, "A useful update is specific and gives status plus evidence."),
        ("What should you do when a requirement is unclear?", ["Guess", "Ignore it", "Ask a focused clarification question", "Wait silently"], 2, "Clarifying early prevents rework."),
        ("Constructive feedback should be...", ["Personal and vague", "Specific and respectful", "Publicly embarrassing", "Only negative"], 1, "Useful feedback focuses on observable behaviour and improvement."),
        ("For an important decision, it is best to...", ["Keep no record", "Communicate the decision and next steps", "Tell only one person", "Avoid deadlines"], 1, "Documenting decisions and next steps creates shared understanding.")
    ]
}

def _skill_key(name):
    n = (name or "").lower()
    if "python" in n: return "python"
    if "sql" in n or "database" in n: return "sql"
    if "power bi" in n or "powerbi" in n or "bi" == n: return "power bi"
    if "communication" in n: return "communication"
    return "general"

def build_employee_context(data):
    profile = data.get("profile") or {}
    skills = data.get("skills") or []
    gaps = data.get("skill_gaps") or []
    courses = data.get("courses") or []
    recommendations = data.get("recommendations") or []
    lines = [
        f"Employee: {profile.get('full_name', 'Employee')}",
        f"Role: {profile.get('role_name') or 'Not assigned'}",
        f"Department: {profile.get('department_name') or 'Not assigned'}",
        "Recorded skills: " + (", ".join(f"{s['skill_name']} (level {s['proficiency_level']}/5)" for s in skills) or "No skill levels recorded"),
        "Skill gaps: " + (", ".join(f"{g['skill_name']} (current {g['current_level']}/5, required {g['required_level']}/5)" for g in gaps) or "No recorded role skill gaps"),
        "Courses: " + (", ".join(f"{c['course_title']} ({c.get('progress', 0)}%)" for c in courses) or "No enrolled courses"),
        "Recommended courses: " + (", ".join(c['course_title'] for c in recommendations) or "None listed")
    ]
    return "\n".join(lines)

def create_learning_plan(data, goal, duration_days=7, minutes_per_day=30):
    """Create a varied, role-aware plan from the employee's real skill gaps."""
    profile = data.get("profile") or {}
    gaps = sorted(data.get("skill_gaps") or [], key=lambda x: x.get("skill_gap", 0), reverse=True)
    recommendations = data.get("recommendations") or []
    skills = data.get("skills") or []
    if not goal or not goal.strip():
        raise ValueError("Please describe what you want to achieve.")

    goal_lower = goal.lower()
    # Prioritise the skill explicitly mentioned in the employee's goal.
    goal_matches = []
    for item in gaps:
        name = item.get("skill_name", "")
        if name and name.lower() in goal_lower:
            goal_matches.append(item)
    ordered_gaps = goal_matches + [g for g in gaps if g not in goal_matches]
    focus = []
    for item in ordered_gaps:
        if item.get("skill_name") and item["skill_name"] not in focus:
            focus.append(item["skill_name"])
    for item in skills:
        name = item.get("skill_name")
        if name and name.lower() in goal_lower and name not in focus:
            focus.insert(0, name)
    if not focus:
        focus = [item["skill_name"] for item in skills[:3] if item.get("skill_name")]
    if not focus:
        focus = ["Your learning goal"]

    # Skill-specific, varied activities: learn, practise, build, review.
    activities = {
        "power bi": [
            ("Understand the workspace", "Explore Power BI Desktop, identify Report, Data and Model views, and import a sample sales dataset."),
            ("Clean and prepare data", "Use Power Query to rename columns, remove duplicates, check data types and handle missing values."),
            ("Build visuals", "Create a bar chart, line chart and KPI card. Add clear titles and readable labels."),
            ("Learn DAX basics", "Create Total Sales and Average Sales measures, then compare the results by category."),
            ("Model the data", "Create or inspect relationships between a sales table and dimension tables. Explain the relationship direction."),
            ("Create a report page", "Build a one-page sales report with at least three visuals and one interactive slicer."),
            ("Review and present", "Check your report for accuracy and give a two-minute explanation of three insights.")
        ],
        "data analysis": [
            ("Define an analysis question", "Choose a business question, identify the data needed and write down the metric you will investigate."),
            ("Prepare the dataset", "Check missing values, duplicates, data types and unusual values in a small dataset."),
            ("Explore the data", "Calculate count, mean, median and range. Identify at least two patterns."),
            ("Visualise findings", "Create suitable charts and write one sentence explaining what each chart shows."),
            ("Interpret results", "Compare groups or time periods and distinguish observations from assumptions."),
            ("Make a recommendation", "Write two evidence-based recommendations for the business question."),
            ("Communicate insights", "Prepare a short summary with the question, method, findings and next step.")
        ],
        "sql": [
            ("Review query foundations", "Practise SELECT, FROM, WHERE and ORDER BY on a sample employee or sales table."),
            ("Filter and aggregate", "Use comparison operators, AND/OR, GROUP BY and COUNT/SUM/AVG."),
            ("Practise joins", "Join two related tables and explain the key used to connect them."),
            ("Use subqueries", "Write a query that filters records using the result of an inner query."),
            ("Work with dates", "Filter records by date range and group results by month."),
            ("Check query quality", "Use aliases, readable formatting and test your query against expected results."),
            ("Mini project", "Write three queries that answer practical business questions and explain each result.")
        ],
        "python": [
            ("Review Python basics", "Practise variables, data types, conditions and simple input/output."),
            ("Work with collections", "Create and update lists and dictionaries; retrieve and loop through their values."),
            ("Write functions", "Create two reusable functions with parameters and return values."),
            ("Practise data handling", "Read a small CSV file and inspect rows and columns using Python."),
            ("Clean data", "Handle missing values and convert a column to the correct data type."),
            ("Analyse and summarise", "Calculate a count, average and maximum, then print a clear summary."),
            ("Mini project", "Create a small script that reads a dataset and reports three useful findings.")
        ],
        "communication": [
            ("Set a clear message", "Write a short update that states the task, current status and next action."),
            ("Practise active listening", "Summarise a colleague's request in your own words and ask one clarifying question."),
            ("Structure an explanation", "Explain a technical concept using purpose, steps and an example."),
            ("Write professionally", "Draft a concise email with a clear subject, context, request and deadline."),
            ("Give constructive feedback", "Practise feedback that is specific, respectful and focused on an observable action."),
            ("Present an update", "Prepare a one-minute spoken update with progress, issue and next step."),
            ("Reflect and improve", "Review your messages and identify two changes that would make them clearer.")
        ]
    }
    def template_for(skill):
        key = _skill_key(skill)
        if key in activities:
            return activities[key]
        return [
            ("Understand the fundamentals", f"Define {skill}, list its main concepts and identify one workplace use case."),
            ("Explore a practical example", f"Find or create a simple example that demonstrates how {skill} is used."),
            ("Practise the basics", f"Complete a short beginner exercise using {skill} and note any difficulties."),
            ("Build a small task", f"Use {skill} to complete one small task related to your current role."),
            ("Review your work", f"Check your result, identify mistakes and write down what you learned about {skill}."),
            ("Apply it at work", f"Describe how {skill} could improve a real task in your department."),
            ("Demonstrate learning", f"Create a short summary or mini-example showing what you can now do with {skill}.")
        ]

    plan = [
        f"### Your {duration_days}-day learning roadmap",
        f"**Goal:** {goal.strip()}",
        f"**Current role:** {profile.get('role_name') or 'Not assigned'}",
        f"**Daily commitment:** {minutes_per_day} minutes",
        f"**Priority skills:** {', '.join(focus[:3])}",
        "",
        "### Your daily activities"
    ]
    for day in range(1, duration_days + 1):
        skill = focus[(day - 1) % len(focus)]
        week_day = (day - 1) % 7
        title, task = template_for(skill)[week_day]
        # Add a short, achievable time breakdown.
        learn_mins = max(5, int(minutes_per_day * 0.35))
        practice_mins = max(5, int(minutes_per_day * 0.5))
        review_mins = max(3, minutes_per_day - learn_mins - practice_mins)
        plan.extend([
            f"**Day {day} — {skill}: {title}**",
            task,
            f"*Suggested time:* {learn_mins} min learn · {practice_mins} min practise · {review_mins} min review",
            ""
        ])
    plan.extend([
        "### End-of-plan outcome",
        f"By the end of {duration_days} days, complete one practical task related to **{focus[0]}**, review your notes and retake the relevant skill assessment.",
        "",
        "### Progress checklist",
        "- [ ] Complete the daily learning activity",
        "- [ ] Record one thing learned each day",
        "- [ ] Save evidence of your practical work",
        "- [ ] Review your progress and identify the next skill to develop"
    ])
    return "\n".join(plan)

def generate_tutor_lesson(topic, style="Beginner-friendly"):
    topic = topic.strip()
    if not topic:
        raise ValueError("Enter a topic you would like to learn.")
    key = _skill_key(topic)
    lessons = {
        "python": ("Python", "Python is a programming language used to automate tasks, analyse data and build applications.", "A variable stores a value. A function groups reusable instructions. A list stores multiple items.", "Example: `numbers = [2, 4, 6]` then `sum(numbers)` returns `12`.", "Create a list of five numbers and calculate its average."),
        "sql": ("SQL", "SQL (Structured Query Language) is used to work with data stored in relational databases.", "SELECT chooses columns, FROM identifies a table, WHERE filters rows, and ORDER BY sorts results.", "Example: `SELECT name, salary FROM employees WHERE salary > 50000 ORDER BY salary DESC;`", "Write a query to show the names of employees in the Sales department."),
        "power bi": ("Power BI", "Power BI helps connect, transform, model and visualise data in interactive reports.", "Power Query prepares data, the model defines relationships, DAX creates calculations, and visuals communicate findings.", "Example measure: `Total Sales = SUM(Sales[Amount])`.", "Create a card visual for total sales and a bar chart showing sales by category."),
        "communication": ("Workplace communication", "Workplace communication is the clear exchange of information, ideas, expectations and feedback.", "Be clear, choose the right channel, listen actively, confirm decisions and state owners and deadlines.", "Example update: 'The dashboard is complete. I tested the filters; I will share the report by 3 PM.'", "Rewrite a vague status update into a clear update with status, evidence and next step.")
    }
    if key in lessons:
        title, intro, concepts, example, exercise = lessons[key]
    else:
        title = topic.title()
        intro = f"Let's learn **{title}** by connecting its purpose to a practical workplace situation."
        concepts = "Start by defining the topic, identifying its main components, and understanding when each component is used."
        example = f"Practical example: describe one task at work where **{title}** could help, then outline the steps you would take."
        exercise = f"Write down three important concepts related to {title} and give a real-world example for each."
    depth = "Keep the explanation simple and build up from the basics." if "beginner" in style.lower() else "Include practical detail and explain the reasoning behind each step."
    return f"""### {title}: guided lesson

{intro}

**Key ideas**

{concepts}

**Practical example**

{example}

**Try it yourself**

{exercise}

**Learning tip:** {depth}
"""

def get_assessment_questions(skill_name):
    key = _skill_key(skill_name)
    if key not in QUESTION_BANK:
        # Generic but valid assessment for skills without a dedicated bank.
        return [
            (f"What is the best first step when learning {skill_name}?", ["Practise without a goal", "Understand the fundamentals", "Avoid feedback", "Memorise without context"], 1, "Start with the fundamentals and build through guided practice."),
            (f"How can you improve your {skill_name} ability?", ["Avoid practical work", "Practise regularly and seek feedback", "Never review mistakes", "Only read titles"], 1, "Regular practice and feedback support skill development."),
            (f"What is a good way to check your understanding of {skill_name}?", ["Explain it with an example", "Skip exercises", "Avoid questions", "Guess"], 0, "Explaining a concept with an example is a useful check of understanding."),
            (f"When facing a difficult {skill_name} task, what should you do?", ["Break it into smaller steps", "Give up immediately", "Ignore requirements", "Make random changes"], 0, "Breaking complex tasks into smaller steps makes them manageable."),
            (f"Why review your {skill_name} work?", ["To identify improvements", "To hide errors", "To avoid learning", "It has no value"], 0, "Review helps identify errors and areas to improve.")
        ]
    return QUESTION_BANK[key]

def save_assessment_result(user_id, skill_name, score_percent):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT assessment_id FROM assessments WHERE lower(assessment_name)=lower(?)",
            (f"{skill_name} Skills Check",)
        ).fetchone()
        if row:
            assessment_id = row["assessment_id"]
        else:
            skill = conn.execute(
                "SELECT skill_id FROM skills WHERE lower(skill_name)=lower(?)",
                (skill_name,)
            ).fetchone()
            cur = conn.execute(
                "INSERT INTO assessments (assessment_name, skill_id, description) VALUES (?, ?, ?) RETURNING assessment_id",
                (f"{skill_name} Skills Check", skill["skill_id"] if skill else None, "GrowWise local knowledge check")
            )
            assessment_id = cur.fetchone()["assessment_id"]
        conn.execute(
            "INSERT INTO assessment_results (user_id, assessment_id, score) VALUES (?, ?, ?)",
            (user_id, assessment_id, float(score_percent))
        )
        conn.commit()
    finally:
        conn.close()
